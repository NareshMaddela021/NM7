// Placement aptitude tests (/me/practice/aptitude/test?topic=&review=<test id>).
//  Setup: a mixed test (20 questions in 25 minutes, drawn across the live topics) or one topic (10 in 12 minutes);
//    ?topic=<id> also offers a topic whose questions are in the app but not live yet. My past tests are listed.
//  Run: a countdown, one question at a time; skip, flag, go back, jump from the question map; Submit, or it submits
//    by itself when the time is up.
//  Result: score, accuracy, skipped, average time per question, the question map (right / wrong / skipped; tap one to
//    see it with the solution), topic-wise bars and "What to practise next". The test is saved to my account.
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { IcArrowLeft, IcArrowRight, IcClock, IcFlag, IcTarget } from '../../../components/icons';
import { LETTERS, LEVEL_NAME, TEST_KINDS, aptTopicById, aptTopics, clock, loadPassages, loadTopic, pickSet, scoreTest, stateOf, topicOfId } from '../../../lib/aptitude';
import { loadTest, saveTest, useAptitude } from '../../../lib/aptitude/store';
import { Level } from './PracticeHome';
import { Explain, Options, QuestionBody } from './aptitude/parts';
import '../../../styles/practice.css';

const topicName = (id) => aptTopicById(id)?.name || id;
const STATE_NAME = { right: 'right', wrong: 'wrong', skipped: 'skipped' };

async function loadPools(ids) {
  const lists = await Promise.all(ids.map((t) => loadTopic(t)));
  const passages = Object.assign({}, ...(await Promise.all(ids.map((t) => loadPassages(t)))));
  return { pool: Object.fromEntries(ids.map((t, k) => [t, lists[k]])), passages };
}

function Setup({ want, onStart, busy, tests }) {
  const live = aptTopics().filter((t) => t.live);
  const extra = aptTopicById(want);
  const choices = extra?.available && !extra.live ? [...live, extra] : live;
  const [kind, setKind] = useState(want && extra?.available ? 'topic' : live.length ? 'mixed' : 'topic');
  const [topic, setTopic] = useState(extra?.available ? extra.id : choices[0]?.id || '');
  if (!choices.length) {
    return <div className="px-soon" data-testid="ap-test-soon"><strong>Tests open once the first topic is live.</strong></div>;
  }
  const k = TEST_KINDS[kind];
  return (
    <div className="stack g16">
      <section className="px-card stack g12" aria-labelledby="ap-h-setup">
        <h2 className="mcard-title" id="ap-h-setup">Choose a test</h2>
        <div className="ap-kinds" role="radiogroup" aria-label="Kind of test">
          {live.length > 0 && (
            <button type="button" role="radio" aria-checked={kind === 'mixed'} className="ap-kind" onClick={() => setKind('mixed')} data-testid="ap-kind-mixed">
              <strong>Mixed test</strong>
              <span className="small muted">{TEST_KINDS.mixed.count} questions · {TEST_KINDS.mixed.seconds / 60} minutes · across {live.length} topic{live.length > 1 ? 's' : ''}</span>
            </button>
          )}
          <button type="button" role="radio" aria-checked={kind === 'topic'} className="ap-kind" onClick={() => setKind('topic')} data-testid="ap-kind-topic">
            <strong>One topic</strong>
            <span className="small muted">{TEST_KINDS.topic.count} questions · {TEST_KINDS.topic.seconds / 60} minutes</span>
          </button>
        </div>
        {kind === 'topic' && (
          <label className="stack g4">
            <span className="small">Topic</span>
            <select className="input" value={topic} onChange={(e) => setTopic(e.target.value)} data-testid="ap-test-topic">
              {choices.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
            </select>
          </label>
        )}
        <p className="small muted" style={{ margin: 0 }}>You can skip, flag and come back to any question. The test submits by itself when the time is up. There are no minus marks.</p>
        <button type="button" className="btn btn-signal px-go" style={{ alignSelf: 'flex-start' }} disabled={busy} onClick={() => onStart(kind, kind === 'topic' ? topic : null)} data-testid="ap-start">
          {busy ? 'Getting the questions...' : `Start: ${k.count} questions, ${k.seconds / 60} minutes`}<IcArrowRight size={16} />
        </button>
      </section>
      {tests.length > 0 && (
        <section className="stack g8" aria-labelledby="ap-h-past">
          <h2 className="mcard-title" id="ap-h-past">Your past tests</h2>
          <ul className="px-list">
            {tests.slice(0, 10).map((t) => (
              <li key={t.id}>
                <Link className="px-row ap-past" to={`/me/practice/aptitude/test?review=${encodeURIComponent(t.id)}`}>
                  <span className="px-id">{new Date(t.at).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' })}</span>
                  <span style={{ minWidth: 0 }}>{t.kind === 'mixed' ? 'Mixed test' : topicName(t.topic)}</span>
                  <strong>{t.right}/{t.total}</strong>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}

function Runner({ test, onDone }) {
  const { questions, limit, passages } = test;
  const [items, setItems] = useState(() => questions.map(() => ({ choice: null, flagged: false, seconds: 0, seen: false })));
  const [cur, setCur] = useState(0);
  const [left, setLeft] = useState(limit);
  const [confirm, setConfirm] = useState(false);
  const startedAt = useRef(Date.now());
  const entered = useRef(Date.now());
  const itemsRef = useRef(items);
  const curRef = useRef(0);
  const done = useRef(false);
  itemsRef.current = items;
  curRef.current = cur;
  /** The items with the current question's time added. */
  const closeTime = useCallback(() => {
    const now = Date.now();
    const add = Math.round((now - entered.current) / 1000);
    entered.current = now;
    const next = itemsRef.current.map((x, k) => (k === curRef.current ? { ...x, seconds: x.seconds + add, seen: true } : x));
    itemsRef.current = next;
    return next;
  }, []);
  const finish = useCallback(() => {
    if (done.current) return;
    done.current = true;
    const final = closeTime();
    onDone(final, Math.min(limit, Math.round((Date.now() - startedAt.current) / 1000)));
  }, [closeTime, limit, onDone]);
  useEffect(() => {
    const id = setInterval(() => {
      const l = Math.max(0, limit - Math.floor((Date.now() - startedAt.current) / 1000));
      setLeft(l);
      if (l <= 0) finish();
    }, 1000);
    return () => clearInterval(id);
  }, [limit, finish]);
  const move = (to) => {
    if (to < 0 || to >= questions.length) return;
    setItems(closeTime());
    setCur(to);
    setConfirm(false);
  };
  const set = (patch) => setItems((xs) => xs.map((x, k) => (k === cur ? { ...x, ...patch } : x)));
  const q = questions[cur];
  const it = items[cur];
  const answered = items.filter((x) => x.choice !== null).length;
  const flagged = items.filter((x) => x.flagged).length;
  const low = left <= 60;
  return (
    <div className="stack g12" data-testid="ap-run">
      <div className="ap-run-bar">
        <span className="small"><strong>Question {cur + 1}</strong> of {questions.length}</span>
        <span className="ap-timer" data-low={low || undefined} role="timer" aria-label={`Time left ${clock(left)}`} data-testid="ap-left"><IcClock size={16} />{clock(left)}</span>
        <button type="button" className="btn btn-signal" onClick={() => setConfirm(true)} data-testid="ap-submit">Submit</button>
      </div>
      {low && left > 0 && <p className="sr-only" aria-live="polite">{left > 30 ? 'One minute left.' : ''}</p>}
      {confirm && (
        <div className="pp-confirm" role="alertdialog" aria-label="Submit the test?">
          <p><strong>Submit the test now?</strong> {answered} of {questions.length} answered{flagged ? `, ${flagged} flagged` : ''}. Questions you did not answer count as skipped.</p>
          <div className="px-actions">
            <button type="button" className="btn btn-signal" onClick={finish} data-testid="ap-submit-yes">Yes, submit</button>
            <button type="button" className="btn btn-outline" onClick={() => setConfirm(false)}>Keep going</button>
          </div>
        </div>
      )}
      <article className="px-card ap-card" aria-label={`Question ${cur + 1}`}>
        <div className="ap-q-head">
          <span className="small muted">{topicName(q.topic)}</span>
          <Level level={q.level} />
          {it.flagged && <span className="ap-flagged"><IcFlag size={14} />Flagged</span>}
        </div>
        <QuestionBody q={q} passage={passages[q.passage]} />
        <Options q={q} chosen={it.choice} onChoose={(k) => set({ choice: k })} name="ap-t" />
        <div className="px-actions">
          {it.choice !== null && <button type="button" className="btn btn-outline" onClick={() => set({ choice: null })}>Clear answer</button>}
          <button type="button" className="btn btn-outline" aria-pressed={it.flagged} onClick={() => set({ flagged: !it.flagged })} data-testid="ap-flag"><IcFlag size={16} />{it.flagged ? 'Unflag' : 'Flag for review'}</button>
        </div>
        <div className="px-nav">
          <button type="button" className="btn btn-outline" disabled={cur === 0} onClick={() => move(cur - 1)} data-testid="ap-t-prev"><IcArrowLeft size={16} />Previous</button>
          {cur < questions.length - 1
            ? <button type="button" className="btn btn-outline" onClick={() => move(cur + 1)} data-testid="ap-t-next">{it.choice === null ? 'Skip' : 'Next'}<IcArrowRight size={16} /></button>
            : <button type="button" className="btn btn-signal" onClick={() => setConfirm(true)}>Finish</button>}
        </div>
      </article>
      <section className="stack g8" aria-labelledby="ap-h-map">
        <h2 className="small" id="ap-h-map" style={{ margin: 0 }}>Question map · {answered} answered{flagged ? ` · ${flagged} flagged` : ''}</h2>
        <ol className="ap-map">
          {items.map((x, k) => {
            const state = x.choice !== null ? 'answered' : x.seen ? 'skipped' : undefined;
            return (
              <li key={k}>
                <button type="button" className="ap-map-btn" data-state={state} data-flag={x.flagged || undefined} aria-current={k === cur ? 'true' : undefined} onClick={() => move(k)}
                  aria-label={`Question ${k + 1}${state ? `, ${state}` : ''}${x.flagged ? ', flagged' : ''}`}>{k + 1}</button>
              </li>
            );
          })}
        </ol>
      </section>
    </div>
  );
}

function Result({ test, saveNote }) {
  const r = useMemo(() => scoreTest(test.items, test.usedSeconds), [test]);
  const [open, setOpen] = useState(null);
  const pick = open === null ? null : test.items[open];
  return (
    <div className="stack g16" data-testid="ap-result">
      <section className="px-card stack g12" aria-labelledby="ap-h-score">
        <h2 className="mcard-title" id="ap-h-score">{test.kind === 'mixed' ? 'Mixed test' : `${topicName(test.topic)} test`}: your result</h2>
        <dl className="ap-stats">
          <div><dt>Score</dt><dd data-testid="ap-score">{r.right}/{r.total}</dd></div>
          <div><dt>Accuracy</dt><dd>{r.accuracy}%</dd></div>
          <div><dt>Skipped</dt><dd>{r.skipped}</dd></div>
          <div><dt>Average time</dt><dd>{clock(r.avgSeconds)}<span className="xs muted"> per question</span></dd></div>
        </dl>
        <span className="small muted">{r.right} right, {r.wrong} wrong, {r.skipped} skipped · time used {clock(r.usedSeconds)}{test.limitSeconds ? ` of ${clock(test.limitSeconds)}` : ''}</span>
        {saveNote && <span className="xs muted" role="status">{saveNote}</span>}
      </section>
      <section className="stack g8" aria-labelledby="ap-h-rmap">
        <h2 className="mcard-title" id="ap-h-rmap">Question map</h2>
        <span className="xs muted">Tap a question to see it with the solution.</span>
        <ol className="ap-map">
          {test.items.map((x, k) => {
            const s = stateOf(x);
            return (
              <li key={x.q.id}>
                <button type="button" className="ap-map-btn" data-state={s} aria-current={open === k ? 'true' : undefined} onClick={() => setOpen(open === k ? null : k)} aria-label={`Question ${k + 1}, ${STATE_NAME[s]}`} data-testid={`ap-r-${k}`}>{k + 1}</button>
              </li>
            );
          })}
        </ol>
        {pick && (
          <article className="px-card ap-card" aria-label={`Question ${open + 1} review`} data-testid="ap-review">
            <div className="ap-q-head">
              <strong>Question {open + 1}</strong>
              <span className="small muted">{topicName(pick.q.topic)}</span>
              <Level level={pick.q.level} />
              <span className={`ap-state ap-state-${stateOf(pick)}`}>{stateOf(pick) === 'right' ? 'Right' : stateOf(pick) === 'wrong' ? `Wrong: you chose ${LETTERS[pick.choice]}` : 'Skipped'}</span>
            </div>
            <QuestionBody q={pick.q} passage={test.passages?.[pick.q.passage]} />
            <Options q={pick.q} chosen={pick.choice} locked result name="ap-r" />
            <Explain q={pick.q} chosen={pick.choice} />
            <Link to={`/me/practice/aptitude/${pick.q.topic}?q=${pick.q.id}`} className="small">Practise this question again</Link>
          </article>
        )}
      </section>
      <section className="stack g8" aria-labelledby="ap-h-topics">
        <h2 className="mcard-title" id="ap-h-topics">Topic-wise</h2>
        <ul className="ap-bars">
          {r.topics.map((t) => (
            <li key={t.topic}>
              <span className="row g8" style={{ justifyContent: 'space-between' }}><span className="small">{topicName(t.topic)}</span><span className="small"><strong>{t.right}</strong> of {t.total}</span></span>
              <span className="px-bar" role="img" aria-label={`${topicName(t.topic)}: ${t.right} of ${t.total} right`}><span style={{ width: `${t.pct}%` }} /></span>
            </li>
          ))}
        </ul>
      </section>
      <section className="px-card stack g8" aria-labelledby="ap-h-next" data-testid="ap-next-up">
        <h2 className="mcard-title" id="ap-h-next"><IcTarget size={18} /> What to practise next</h2>
        {r.next.length ? (
          <ul className="pp-similar">
            {r.next.map((n) => (
              <li key={n.topic}>
                <span className="small">{topicName(n.topic)}: {n.missed} missed ({n.pct}% right), mostly {LEVEL_NAME[n.level]}</span>
                <Link className="btn btn-outline" to={`/me/practice/aptitude/${n.topic}?level=${n.level}`}>Practise</Link>
              </li>
            ))}
          </ul>
        ) : <span className="small">Every question right. Try a harder topic or a mixed test.</span>}
      </section>
    </div>
  );
}

export default function AptitudeTest() {
  const [params, setParams] = useSearchParams();
  const want = params.get('topic');
  const review = params.get('review');
  const mine = useAptitude();
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const [running, setRunning] = useState(null);
  const [result, setResult] = useState(null);
  const [saveNote, setSaveNote] = useState('');
  const [justSaved, setJustSaved] = useState([]);
  useEffect(() => {
    if (!review) return undefined;
    let on = true;
    setResult(null); setErr('');
    (async () => {
      const t = await loadTest(review);
      if (!t) throw new Error('This test isn\'t here.');
      const ids = [...new Set(t.items.map((x) => topicOfId(x.qid)).filter(Boolean))];
      const { pool, passages } = await loadPools(ids);
      const byId = new Map(Object.values(pool).flat().map((q) => [q.id, q]));
      const items = t.items.filter((x) => byId.has(x.qid)).map((x) => ({ q: byId.get(x.qid), choice: x.choice ?? null, seconds: x.seconds || 0, flagged: !!x.flagged }));
      if (on) setResult({ kind: t.kind, topic: t.topic, items, usedSeconds: t.usedSeconds, limitSeconds: t.limitSeconds, passages });
    })().catch((e) => on && setErr(e.message || 'The test did not load.'));
    return () => { on = false; };
  }, [review]);
  const start = async (kind, topic) => {
    setBusy(true); setErr('');
    try {
      const ids = kind === 'mixed' ? aptTopics().filter((t) => t.live).map((t) => t.id) : [topic];
      const { pool, passages } = await loadPools(ids);
      const cfg = TEST_KINDS[kind];
      const questions = pickSet(pool, cfg.count, Date.now());
      if (!questions.length) throw new Error('No questions in this topic yet.');
      setRunning({ kind, topic, questions, passages, limit: cfg.seconds });
      if (typeof window !== 'undefined' && window.scrollTo) window.scrollTo({ top: 0 });
    } catch (e) { setErr(e.message || 'The questions did not load. Check your connection and try again.'); } finally { setBusy(false); }
  };
  const done = useCallback(async (items, used) => {
    const t = running;
    const full = { kind: t.kind, topic: t.topic, limitSeconds: t.limit, usedSeconds: used, passages: t.passages, items: t.questions.map((q, k) => ({ q, choice: items[k].choice, seconds: items[k].seconds, flagged: items[k].flagged })) };
    setRunning(null); setResult(full); setSaveNote('Saving your result...');
    try {
      const saved = await saveTest({ kind: full.kind, topic: full.topic, limitSeconds: full.limitSeconds, usedSeconds: used, items: full.items.map((x) => ({ qid: x.q.id, choice: x.choice, right: x.choice === x.q.answer, seconds: x.seconds, flagged: x.flagged })) });
      if (saved?.id) setJustSaved((xs) => [saved, ...xs]);
      setSaveNote('Saved to your practice history.');
    } catch (e) { setSaveNote(`Not saved: ${e.message}`); }
  }, [running]);
  const again = () => { setResult(null); setSaveNote(''); if (review) setParams((p) => { const n = new URLSearchParams(p); n.delete('review'); return n; }); };
  return (
    <div className="stack g16">
      {!running && <Link className="px-back" to="/me/practice/aptitude"><IcArrowLeft size={16} />Placement aptitude</Link>}
      {!running && <MeHead title="Aptitude test" sub="Timed practice in the pattern of campus placement tests. Practice results are only for you; they never count as a verified score." />}
      {err && <p className="px-note bad" role="alert">{err}</p>}
      {running ? <Runner test={running} onDone={done} />
        : result ? (
          <>
            <Result test={result} saveNote={review ? '' : saveNote} />
            <div className="px-actions">
              <button type="button" className="btn btn-signal" onClick={again} data-testid="ap-again-test">Take another test</button>
              <Link className="btn btn-outline" to="/me/practice/aptitude">All topics</Link>
            </div>
          </>
        ) : review && !err ? <p className="muted" role="status">Loading the test...</p>
          : <Setup want={want} onStart={start} busy={busy} tests={[...justSaved, ...mine.tests.filter((t) => !justSaved.some((x) => x.id === t.id))]} />}
    </div>
  );
}
