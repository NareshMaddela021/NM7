// The report of a mock company test (/me/practice/mock/report/:id): the total and per-section score, accuracy, the
// questions skipped and average time per question (the server's clock), the tab-switch and full-screen counts, the
// weak topics (each opens its practice page, an SQL, coding or aptitude one also its live nm7 Courses lessons; only answered questions count, with a note when over half the test was
// skipped), the full review (aptitude and verbal: every question with my answer, the right one and the solution;
// coding: my code and its test results; SQL: my query and its result on each dataset) and my attempt history (best
// score and trend per test, filter by test). Sections of a shared-timer block say so; their time used is the time
// spent on their questions. An essay section (Infosys- and Wipro-style) shows my essay and its feedback: the AI's
// scores, corrections, tips and an improved paragraph, or the basic checks with a note when the AI feedback is still
// to come (today's AI checks used up, or the AI unavailable); its score is the AI's overall score scaled to its marks,
// or the basic checks' score.
import { useEffect, useMemo, useState } from 'react';
import { Link, Navigate, useParams } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { IcArrowLeft, IcCheck, IcTarget, IcX } from '../../../components/icons';
import { LETTERS, LEVEL_NAME, clock, loadPassages, loadTopic } from '../../../lib/aptitude';
import { problemById } from '../../../lib/coding';
import { loadProblem as loadSqlProblem } from '../../../lib/sql';
import { langById } from '../../../lib/coding/langs';
import { sectionSkipped, skippedCount, skippedNote, topicName, weakTopics } from '../../../lib/mock';
import { aptTopicLessons, codingTopicLessons, topicLessons } from '../../../lib/lessons/links';
import { LessonChips } from '../courses/LessonLinks';
import { getReport, listTests, mockAvailable } from '../../../lib/mock/api';
import { Level } from './PracticeHome';
import { Explain, Options, QuestionBody, QuestionMap } from './aptitude/parts';
import { History } from './MockHome';
import { NotAvailable } from './MockAttempt';
import EssayFeedback from './essay/EssayFeedback';
import SharePrompt from '../../../components/SharePrompt';
import '../../../styles/practice.css';

const itemState = (x) => (x.choice === null || x.choice === undefined ? 'skipped' : x.right ? 'right' : 'wrong');
const when = (ms) => { try { return new Date(ms).toLocaleString('en-IN', { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' }); } catch { return ''; } };

/** One aptitude / verbal question in the review: the full question (with its solution) from the practice content. */
function McqReview({ item, n }) {
  const [q, setQ] = useState(null);
  const [passages, setPassages] = useState({});
  useEffect(() => {
    let on = true;
    Promise.all([loadTopic(item.topic), loadPassages(item.topic)]).then(([list, ps]) => {
      if (!on) return;
      setQ(list.find((x) => x.id === item.qid) || null);
      setPassages(ps);
    }, () => on && setQ(false));
    return () => { on = false; };
  }, [item.qid, item.topic]);
  const s = itemState(item);
  return (
    <article className="px-card ap-card" aria-label={`Question ${n} review`} data-testid="mk-review">
      <div className="ap-q-head">
        <strong>Question {n}</strong>
        <span className="small muted">{topicName('aptitude', item.topic)}</span>
        <Level level={item.level} />
        <span className={`ap-state ap-state-${s}`}>{s === 'right' ? 'Right' : s === 'wrong' ? `Wrong: you chose ${LETTERS[item.choice]}, the answer is ${LETTERS[item.answer]}` : `Skipped: the answer is ${LETTERS[item.answer]}`}</span>
        <span className="xs muted">{clock(item.seconds)} on it</span>
      </div>
      {q === null && <p className="muted small" role="status">Loading the question...</p>}
      {q === false && <p className="px-note bad" role="alert">The question did not load. Check your connection.</p>}
      {q && (
        <>
          <QuestionBody q={q} passage={passages[q.passage]} />
          <Options q={{ ...q, answer: item.answer }} chosen={item.choice} locked result name="mk-r" />
          <Explain q={q} chosen={item.choice} />
        </>
      )}
    </article>
  );
}

/** An SQL question in the review: my query and, per dataset (the sample rows, then each hidden one), whether it
 *  matched, with the row counts or the error. */
function SqlReview({ p, n }) {
  const [prob, setProb] = useState(null);
  useEffect(() => {
    let on = true;
    loadSqlProblem(p.pid).then((x) => on && setProb(x), () => {});
    return () => { on = false; };
  }, [p.pid]);
  const r = p.result;
  return (
    <article className="px-card stack g12" aria-label={`SQL question ${n} review`} data-testid={`mk-sql-review-${n - 1}`}>
      <div className="ap-q-head">
        <strong>SQL {n}: {prob?.title || p.pid}</strong>
        <Level level={p.level} />
        <span className="small"><strong>{p.marks}</strong> of {p.max} marks</span>
        {r ? <span className={`ap-state ${r.verdict === 'accepted' ? 'ap-state-right' : 'ap-state-wrong'}`}>{r.verdict === 'accepted' ? 'Accepted' : r.verdict === 'error' ? 'Error' : 'Wrong answer'}: {r.passed} of {r.total} datasets</span>
          : <span className="ap-state ap-state-skipped">Not submitted</span>}
      </div>
      {prob?.text && <p className="small">{prob.text}</p>}
      <div className="stack g4">
        <span className="small muted">Your query (SQLite)</span>
        <pre className="px-pre px-code" data-testid="mk-your-query">{p.code || 'No query written.'}</pre>
      </div>
      {r?.cases?.length > 0 && (
        <div className="stack g4">
          <span className="small muted">Result per dataset</span>
          <ul className="mk-cases" data-testid="mk-sql-datasets">
            {r.cases.map((c, k) => (
              <li key={k} data-ok={c.ok ? 'yes' : 'no'}>
                <span className={`pp-verdict ${c.ok ? 'ok' : 'bad'}`}>{c.ok ? <IcCheck size={14} /> : <IcX size={14} />}{c.input || `Dataset ${k + 1}`}</span>
                <span className="small mk-case-text">{c.error ? `error: ${c.error}` : c.ok ? `matched (${c.got})` : `expected ${c.expected}, got ${c.got || 'nothing'}`}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
      <Link className="small" to={`/me/practice/sql/${encodeURIComponent(p.pid)}`}>Practise this question again</Link>
    </article>
  );
}

function CodingReview({ p, n }) {
  const prob = problemById(p.pid);
  const r = p.result;
  return (
    <article className="px-card stack g12" aria-label={`Problem ${n} review`} data-testid={`mk-code-review-${n - 1}`}>
      <div className="ap-q-head">
        <strong>Problem {n}: {prob?.title || p.pid}</strong>
        <Level level={p.level} />
        <span className="small"><strong>{p.marks}</strong> of {p.max} marks</span>
        {r ? <span className={`ap-state ${r.verdict === 'accepted' ? 'ap-state-right' : 'ap-state-wrong'}`}>{r.verdict === 'accepted' ? 'Accepted' : r.verdict === 'error' ? 'Error' : 'Wrong answer'}: {r.passed} of {r.total} tests passed</span>
          : <span className="ap-state ap-state-skipped">Not submitted</span>}
      </div>
      <div className="stack g4">
        <span className="small muted">Your code{p.lang ? ` (${langById(p.lang).label})` : ''}</span>
        <pre className="px-pre px-code" data-testid="mk-your-code">{p.code || 'No code written.'}</pre>
      </div>
      {r?.cases?.length > 0 && (
        <div className="stack g4">
          <span className="small muted">Test results</span>
          <ul className="mk-cases">
            {r.cases.map((c, k) => (
              <li key={k} data-ok={c.ok ? 'yes' : 'no'}>
                <span className={`pp-verdict ${c.ok ? 'ok' : 'bad'}`}>{c.ok ? <IcCheck size={14} /> : <IcX size={14} />}Test {k + 1}</span>
                <span className="small mk-case-text"><code>{c.input}</code>{c.ok ? '' : c.error ? ` · error: ${c.error}` : ` · expected ${c.expected}, got ${c.got || 'nothing'}`}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
      {prob && <Link className="small" to={`/me/practice/coding/${prob.id}`}>Practise this problem again</Link>}
    </article>
  );
}

/** The essay of an essay section: the topic, what I wrote, how it was scored and its feedback. */
export function EssayReview({ sec }) {
  const e = sec.essay || {};
  const how = e.scoredBy === 'basic' ? 'Scored by the basic checks' : e.scoredBy === 'ai' ? 'Scored by AI feedback' : '';
  const note = e.state === 'checking' ? 'Your essay is being checked. Open this report again in a minute.' : e.note;
  return (
    <article className="px-card stack g12" aria-label="Essay review" data-testid="mk-essay-review">
      <div className="ap-q-head">
        <strong>{e.topic?.title || 'Essay'}</strong>
        <span className="small"><strong>{sec.score}</strong> of {sec.max} marks{e.score10 != null ? ` (${e.score10}/10)` : ''}</span>
        {how && <span className="xs muted" data-testid="mk-essay-how">{how}</span>}
      </div>
      {e.topic?.prompt && <p className="small muted es-prompt">{e.topic.prompt}</p>}
      <p className="es-text" data-testid="mk-essay-text">{e.text || 'No essay written.'}</p>
      <EssayFeedback feedback={e.feedback} basic={e.basic} note={note} waiting={e.state === 'queued' || e.state === 'checking'} />
    </article>
  );
}

function SectionReview({ sec }) {
  const [open, setOpen] = useState(null);
  if (sec.kind === 'essay') return <EssayReview sec={sec} />;
  if (sec.kind === 'coding') return <div className="stack g12">{sec.problems.map((p, k) => (p.type === 'sql' ? <SqlReview key={p.pid} p={p} n={k + 1} /> : <CodingReview key={p.pid} p={p} n={k + 1} />))}</div>;
  return (
    <div className="stack g8">
      <span className="xs muted">Tap a question to see it with the solution.</span>
      <QuestionMap items={sec.items} cur={open} onPick={(k) => setOpen(open === k ? null : k)} stateOf={itemState} testid={`mk-r-${sec.id}`} />
      {open !== null && <McqReview key={sec.items[open].qid} item={sec.items[open]} n={open + 1} />}
    </div>
  );
}

export function Report({ report }) {
  const weak = useMemo(() => weakTopics(report), [report]);
  const note = useMemo(() => skippedNote(report), [report]);
  const noneAnswered = useMemo(() => skippedCount(report).answered === 0, [report]);
  const h = { tab: 0, fullscreen: 0, ...report.honesty };
  return (
    <div className="stack g16" data-testid="mk-report">
      <section className="px-card stack g12" aria-labelledby="mk-h-score">
        <h2 className="mcard-title" id="mk-h-score">{report.name}: your result</h2>
        <span className="small muted">{when(report.startedAt)}</span>
        <dl className="ap-stats">
          <div><dt>Total score</dt><dd data-testid="mk-total">{report.summary.score}/{report.summary.max}</dd></div>
          <div><dt>Percent</dt><dd>{report.summary.pct}%</dd></div>
          <div><dt>Tab switches</dt><dd data-testid="mk-tabs">{h.tab}</dd></div>
          <div><dt>Full-screen exits</dt><dd data-testid="mk-fullscreen">{h.fullscreen}</dd></div>
        </dl>
        <span className="xs muted">Tab switches and full-screen exits are shown only to you, as a reminder of real test conditions. They never change your score.</span>
      </section>
      <section className="stack g8" aria-labelledby="mk-h-sections">
        <h2 className="mcard-title" id="mk-h-sections">Section by section</h2>
        <div className="ap-table-wrap">
          <table className="ap-table mk-table" data-testid="mk-sections">
            <thead><tr><th scope="col">Section</th><th scope="col">Score</th><th scope="col">Accuracy</th><th scope="col">Skipped</th><th scope="col">Average time</th><th scope="col">Time used</th></tr></thead>
            <tbody>
              {report.sections.map((s) => (
                <tr key={s.id} data-testid={`mk-sec-${s.id}`}>
                  <th scope="row">{s.name}{s.endedBy === 'time' ? <span className="xs muted"> (time up)</span> : null}{s.block ? <span className="xs muted" data-testid={`mk-shared-${s.id}`}> (shared timer: {report.blocks?.[s.block]?.name || 'block'})</span> : null}</th>
                  <td>{s.score}/{s.max}</td>
                  <td>{s.accuracy}%</td>
                  <td data-testid={`mk-skipped-${s.id}`}>{s.skipped ?? sectionSkipped(s)}<span className="xs muted"> of {s.count ?? (s.items || s.problems || []).length}</span></td>
                  <td>{clock(s.avgSeconds)}<span className="xs muted"> per {s.kind === 'coding' ? 'problem' : s.kind === 'essay' ? 'essay' : 'question'}</span></td>
                  <td>{clock(s.usedSeconds)} of {clock(s.seconds)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
      <section className="px-card stack g8" aria-labelledby="mk-h-weak" data-testid="mk-weak">
        <h2 className="mcard-title" id="mk-h-weak"><IcTarget size={18} /> Weak topics</h2>
        {note && <p className="px-note" role="note" data-testid="mk-skipped-note">{note}</p>}
        {noneAnswered ? null : weak.length ? (
          <ul className="pp-similar">
            {weak.map((t) => (
              <li key={`${t.kind}-${t.topic}`}>
                <span className="small">{t.name}: {t.right} of {t.answered ?? t.total} answered right ({t.pct}%){t.kind === 'aptitude' ? `, mostly ${LEVEL_NAME[t.level]}` : ''}</span>
                <Link className="btn btn-outline" to={t.to} data-testid={`mk-weak-${t.kind}-${t.topic}`}>Practise</Link>
                {t.kind === 'sql' && <LessonChips lessons={topicLessons(t.topic).filter((l) => l.live).slice(0, 2)} testid={`mk-weak-lessons-${t.topic}`} />}
                {t.kind === 'coding' && <LessonChips lessons={codingTopicLessons(t.topic).filter((l) => l.live).slice(0, 2)} testid={`mk-weak-lessons-${t.topic}`} />}
                {t.kind === 'aptitude' && <LessonChips lessons={aptTopicLessons(t.topic).filter((l) => l.live).slice(0, 2)} testid={`mk-weak-lessons-${t.topic}`} />}
              </li>
            ))}
          </ul>
        ) : <span className="small">No weak topics this time. Weak topics need at least 2 answered questions in a topic.</span>}
      </section>
      <section className="stack g12" aria-labelledby="mk-h-review">
        <h2 className="mcard-title" id="mk-h-review">Full review</h2>
        {report.sections.map((s) => (
          <details key={s.id} className="px-card mk-review-sec" open={s.kind === 'essay' || undefined} data-testid={`mk-review-${s.id}`}>
            <summary><strong>{s.name}</strong><span className="small muted"> · {s.score}/{s.max}</span></summary>
            <SectionReview sec={s} />
          </details>
        ))}
      </section>
    </div>
  );
}

export default function MockReport() {
  const { id } = useParams();
  const [report, setReport] = useState(null);
  const [history, setHistory] = useState(null);
  const [err, setErr] = useState('');
  useEffect(() => {
    if (!mockAvailable()) return undefined;
    let on = true;
    setReport(null); setErr('');
    getReport(id).then((r) => on && setReport(r), (e) => on && setErr(e.message || 'The report did not load.'));
    listTests().then((r) => on && setHistory(r.attempts || []), () => on && setHistory([]));
    return () => { on = false; };
  }, [id]);
  if (report?.status === 'running') return <Navigate to={`/me/practice/mock/attempt/${encodeURIComponent(id)}`} replace />;
  return (
    <div className="stack g16">
      <Link className="px-back" to="/me/practice/mock"><IcArrowLeft size={16} />Mock company tests</Link>
      <MeHead title="Mock test report" sub="Practice results are only for you; they never count as a verified score." />
      {!mockAvailable() ? <NotAvailable />
        : err ? <p className="px-note bad" role="alert">{err}</p>
          : !report ? <p className="muted" role="status">Loading the report...</p>
            : <><Report report={report} />{report.status === 'finished' && <SharePrompt what={{ kind: 'mock', item: id }} label="Share my score" testid="mk-share" />}</>}
      {history && (
        <section className="stack g8" aria-labelledby="mk-h-hist">
          <h2 className="mcard-title" id="mk-h-hist">Your attempts</h2>
          <History attempts={history} here={id} />
        </section>
      )}
      <div className="px-actions">
        <Link className="btn btn-signal" to="/me/practice/mock">Take a test again</Link>
      </div>
    </div>
  );
}
