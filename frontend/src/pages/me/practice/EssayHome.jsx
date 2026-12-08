// Written English (/me/practice/aptitude/essay), part of Placement aptitude: 100 essay topics in ten themes like the
// written-English rounds of campus tests (search by word), "N of 3 left today" for the AI checks, and my essays
// (each opens its feedback). The topics, the essays and the count come from the server (backend/app/seek/essay).
import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { IcArrowLeft, IcClock, IcSearch, IcSpark } from '../../../components/icons';
import { MINUTES, STATE_NAME, TARGET, leftLine, topicsByTheme } from '../../../lib/essay';
import { essayAvailable, listEssays } from '../../../lib/essay/api';
import '../../../styles/practice.css';
import '../../../styles/essay.css';

const day = (ms) => { try { return new Date(ms).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }); } catch { return ''; } };

export function EssayNotAvailable() {
  return (
    <div className="px-soon" data-testid="es-unavailable">
      <strong>Essays are checked on the Nm7 server.</strong>
      <span className="small muted">Open nm7.si and sign in to write one. This preview has no server.</span>
    </div>
  );
}

export function Quota({ data }) {
  if (!data) return null;
  return <span className="row g8 small" data-testid="es-left"><IcSpark size={16} />{data.aiOn === false ? leftLine(data) : `AI checks: ${leftLine(data)}`}</span>;
}

export function MyEssays({ essays }) {
  if (!essays?.length) return <p className="small muted" data-testid="es-mine-empty">No essays yet. Pick a topic to write your first one.</p>;
  return (
    <ul className="px-list" data-testid="es-mine">
      {essays.map((e) => (
        <li key={e.id} className="px-row">
          <Link to={`/me/practice/aptitude/essay/${encodeURIComponent(e.id)}`} style={{ minWidth: 0 }}>
            <strong>{e.title}</strong>
          </Link>
          <span className="xs muted">{day(e.at)} · {e.words} words · {STATE_NAME[e.state] || e.state}{e.overall != null ? ` · ${e.overall}/10` : ''}</span>
        </li>
      ))}
    </ul>
  );
}

export default function EssayHome() {
  const [data, setData] = useState(null);
  const [err, setErr] = useState('');
  const [q, setQ] = useState('');
  useEffect(() => {
    if (!essayAvailable()) return undefined;
    let on = true;
    listEssays().then((r) => on && setData(r), (e) => on && setErr(e.message || 'The topics did not load. Check your connection.'));
    return () => { on = false; };
  }, []);
  const groups = useMemo(() => topicsByTheme(data?.themes, data?.topics, q), [data, q]);
  const [lo, hi] = TARGET;
  return (
    <div className="stack g20">
      <Link className="px-back" to="/me/practice/aptitude"><IcArrowLeft size={16} />Placement aptitude</Link>
      <MeHead title="Written English" sub={`Essay topics like the written-English rounds of campus tests. Write ${lo} to ${hi} words in ${MINUTES} minutes, in paragraphs, and get AI feedback on structure, grammar, vocabulary and relevance, with corrections, tips and an improved paragraph.`} />
      {!essayAvailable() ? <EssayNotAvailable /> : (
        <>
          {err && <p className="px-note bad" role="alert">{err}</p>}
          {!data && !err && <p className="muted" role="status">Loading the topics...</p>}
          {data && (
            <>
              <section className="px-card stack g8">
                <Quota data={data} />
                <span className="xs muted">Each day (India time) you get 3 essays checked by AI. After that your essays are saved with basic checks, and you can check them tomorrow.</span>
              </section>
              <section className="stack g8" aria-labelledby="es-h-mine">
                <h2 className="mcard-title" id="es-h-mine">Your essays</h2>
                <MyEssays essays={data.essays} />
              </section>
              <section className="stack g12" aria-labelledby="es-h-topics">
                <h2 className="mcard-title" id="es-h-topics">Topics</h2>
                <label className="px-search"><IcSearch size={18} /><input className="input" type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search topics, for example: payments, remote work" aria-label="Search essay topics" data-testid="es-search" /></label>
                {groups.map((g) => (
                  <section key={g.id} className="stack g8" aria-labelledby={`es-h-${g.id}`}>
                    <h3 className="small" id={`es-h-${g.id}`}><strong>{g.name}</strong></h3>
                    <ul className="px-grid">
                      {g.topics.map((t) => (
                        <li key={t.id}>
                          <Link className="px-card" to={`/me/practice/aptitude/essay/topic/${encodeURIComponent(t.id)}`} data-testid={`es-topic-${t.id}`}>
                            <strong className="px-card-title">{t.title}</strong>
                            <span className="small muted">{t.prompt}</span>
                            <span className="row g4 xs muted"><IcClock size={14} />{MINUTES} min · {lo} to {hi} words</span>
                          </Link>
                        </li>
                      ))}
                    </ul>
                  </section>
                ))}
                {!groups.length && <p className="small muted">No topic matches. Try another word.</p>}
              </section>
            </>
          )}
        </>
      )}
    </div>
  );
}
