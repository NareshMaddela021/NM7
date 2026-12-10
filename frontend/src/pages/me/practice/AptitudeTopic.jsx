// Placement aptitude practice (/me/practice/aptitude/<topic>?level=&q=<question id>): one question at a time with a
// timer, three hints shown one by one, four options and Check. After checking: right or wrong, why my option is
// wrong, the solution, the shortcut, the common mistake and similar questions; then Next / Previous. Easy / Medium /
// Hard chips filter the list, "All questions" jumps to any question, and the topic shows x/100 solved. A topic whose
// questions are in the app opens here even before it is live (for review); one without questions says Coming soon.
// Live: after a right answer the server's share block may show the once-a-day "Today's set done" panel or the
// first-practice note (PracticeShare), and a Share button only on the first right answer to that question.
// nm7 Courses A3: a topic with live Aptitude, visually lessons shows See how it works, and a question links
// Review: <lesson> (the lesson on its idea), suggested in a note after a wrong answer.
import { Suspense, lazy, useEffect, useMemo, useRef, useState } from 'react';
import { Link, useParams, useSearchParams } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { IcArrowLeft, IcArrowRight, IcCheck, IcClock, IcHelp, IcRefresh, IcX } from '../../../components/icons';
import { LETTERS, LEVELS, LEVEL_NAME, aptTopicById, clock, loadPassages, loadTopic, passageGroup } from '../../../lib/aptitude';
import { useTopicAnswers } from '../../../lib/aptitude/store';
import { Level } from './PracticeHome';
import { Explain, Options, QuestionBody, Similar } from './aptitude/parts';
import DailyBack from './DailyBack';
import PracticeShare, { FirstSolveShare } from '../../../components/PracticeShare';
import { aptReviewLesson, mcqLesson } from '../../../lib/lessons/links'; // E3: an MS Office MCQ's Excel lesson (live ones only)
import { ReviewLesson, TopicLessons } from '../courses/LessonLinks';
import '../../../styles/practice.css';

// nm7 Courses I2: an AI literacy question links the AI basics lessons that teach it (loaded only on that topic)
const AiQuestionLessons = lazy(() => import('../courses/AiLinks').then((m) => ({ default: m.AiQuestionLessons })));

const CHIPS = [['all', 'All'], ...LEVELS.map((l) => [l, LEVEL_NAME[l]])];

/** Seconds since `from`, ticking once a second while `running`. */
export function useTicker(running, resetKey) {
  const [secs, setSecs] = useState(0);
  const start = useRef(Date.now());
  useEffect(() => { start.current = Date.now(); setSecs(0); }, [resetKey]);
  useEffect(() => {
    if (!running) return undefined;
    const id = setInterval(() => setSecs(Math.floor((Date.now() - start.current) / 1000)), 1000);
    return () => clearInterval(id);
  }, [running, resetKey]);
  return secs;
}

function Practice({ q, list, passages, answer, onRecord, index, count, onMove, share }) {
  const [chosen, setChosen] = useState(null);
  const [checked, setChecked] = useState(false);
  const [hints, setHints] = useState(0);
  const [tryKey, setTryKey] = useState(0);
  const secs = useTicker(!checked, `${q.id}:${tryKey}`);
  const right = checked && chosen === q.answer;
  const group = passageGroup(list, q);
  const review = aptReviewLesson(q);
  const check = () => {
    if (chosen === null) return;
    setChecked(true);
    onRecord(q.id, { choice: chosen, right: chosen === q.answer, seconds: secs, hints });
  };
  const again = () => { setChosen(null); setChecked(false); setHints(0); setTryKey((k) => k + 1); };
  return (
    <article className="px-card ap-card" aria-labelledby="ap-q-title" data-testid="ap-question">
      <div className="ap-q-head">
        <h2 className="ap-q-title" id="ap-q-title">Question {index + 1} of {count}</h2>
        <Level level={q.level} />
        {answer?.solved && <span className="px-solved"><IcCheck size={14} />Solved</span>}
        <span className="ap-timer" aria-label={`Time on this question ${clock(secs)}`}><IcClock size={16} />{clock(secs)}</span>
      </div>
      {review && !(checked && !right) && <ReviewLesson lesson={review} />}
      <QuestionBody q={q} passage={passages[q.passage]} passageNote={group.length ? `${group.length} questions on this passage` : ''} />
      <Options q={q} chosen={chosen} onChoose={setChosen} locked={checked} result={checked} />
      {hints > 0 && (
        <ol className="ap-hints" aria-label="Hints">
          {q.hints.slice(0, hints).map((h, k) => <li key={k}><strong>Hint {k + 1}:</strong> {h}</li>)}
        </ol>
      )}
      <div className="px-actions">
        {!checked && <button type="button" className="btn btn-signal" disabled={chosen === null} onClick={check} data-testid="ap-check">Check answer</button>}
        {!checked && hints < q.hints.length && (
          <button type="button" className="btn btn-outline" onClick={() => setHints((h) => h + 1)} data-testid="ap-hint"><IcHelp size={16} />Show hint {hints + 1} of {q.hints.length}</button>
        )}
        {checked && <button type="button" className="btn btn-outline" onClick={again} data-testid="ap-again"><IcRefresh size={16} />Try again</button>}
      </div>
      {checked && (
        <div className="stack g12" aria-live="polite">
          <p className={`px-note ${right ? 'ok' : 'ap-bad'}`} data-testid="ap-verdict">
            {right ? <><IcCheck size={16} /> Right. </> : <><IcX size={16} /> Not right. The answer is {LETTERS[q.answer]}: {q.options[q.answer]}. </>}
            <span className="small">Time: {clock(secs)}{hints ? ` · ${hints} hint${hints > 1 ? 's' : ''}` : ''}</span>
          </p>
          {review && !right && <ReviewLesson lesson={review} nudge />}
          {right && <FirstSolveShare share={share?.qid === q.id ? share : null} what={{ kind: 'answer', item: q.id }} label="Share this" testid="ap-share" />}
          <Explain q={q} chosen={chosen} />
          <ReviewLesson lesson={mcqLesson(q.id)} testid="ap-review-link" />
          <Similar q={q} list={list} />
          {q.topic === 'ai-literacy' && <Suspense fallback={null}><AiQuestionLessons qid={q.id} /></Suspense>}
        </div>
      )}
      <div className="px-nav">
        <button type="button" className="btn btn-outline" disabled={index === 0} onClick={() => onMove(-1)} data-testid="ap-prev"><IcArrowLeft size={16} />Previous</button>
        <button type="button" className="btn btn-outline" disabled={index >= count - 1} onClick={() => onMove(1)} data-testid="ap-next">Next<IcArrowRight size={16} /></button>
      </div>
    </article>
  );
}

export default function AptitudeTopic() {
  const { topic: id } = useParams();
  const topic = aptTopicById(id);
  const [params, setParams] = useSearchParams();
  const level = CHIPS.some(([k]) => k === params.get('level')) ? params.get('level') : 'all';
  const [list, setList] = useState(null);
  const [passages, setPassages] = useState({});
  const [failed, setFailed] = useState(false);
  const { answers, record, error, share } = useTopicAnswers(topic?.available ? topic.id : '');
  useEffect(() => {
    let on = true;
    setList(null); setFailed(false);
    if (topic?.available) {
      Promise.all([loadTopic(topic.id), loadPassages(topic.id)]).then(([qs, ps]) => { if (on) { setList(qs); setPassages(ps); } }, () => on && setFailed(true));
    }
    return () => { on = false; };
  }, [topic?.id, topic?.available]);
  const shown = useMemo(() => (list || []).filter((q) => level === 'all' || q.level === level), [list, level]);
  const qid = params.get('q');
  const index = Math.max(0, shown.findIndex((q) => q.id === qid));
  const q = shown[index];
  const go = (next) => setParams((p) => { const n = new URLSearchParams(p); Object.entries(next).forEach(([k, v]) => (v && v !== 'all' ? n.set(k, v) : n.delete(k))); return n; }, { replace: true });
  const solved = Object.values(answers).filter((a) => a.solved).length;
  useEffect(() => { if (q && typeof window !== 'undefined' && window.scrollTo && qid) window.scrollTo({ top: 0 }); }, [qid, q]);

  if (!topic) {
    return (
      <div className="stack g20">
        <Link className="px-back" to="/me/practice/aptitude"><IcArrowLeft size={16} />Placement aptitude</Link>
        <p>This topic isn&apos;t here. <Link to="/me/practice/aptitude">See all topics</Link></p>
      </div>
    );
  }
  return (
    <div className="stack g16">
      <DailyBack />
      <Link className="px-back" to="/me/practice/aptitude"><IcArrowLeft size={16} />Placement aptitude</Link>
      <MeHead title={topic.name} sub={topic.line} />
      <TopicLessons topic={topic.id} course="aptitude" />
      {topic.intro && (
        <details className="ap-intro" data-testid="ap-intro">
          <summary>How to read the pseudocode</summary>
          <p>{topic.intro}</p>
        </details>
      )}
      {!topic.available ? (
        <div className="px-soon" data-testid="ap-soon"><strong>Coming soon</strong></div>
      ) : failed ? (
        <p className="px-note bad" role="alert">The questions did not load. Check your connection and try again.</p>
      ) : !list ? (
        <p className="muted" role="status">Loading the questions...</p>
      ) : (
        <>
          <div className="stack g4">
            <span className="small"><strong>{solved}/{topic.total}</strong> solved</span>
            <span className="px-bar" role="progressbar" aria-valuenow={solved} aria-valuemin={0} aria-valuemax={topic.total} aria-label={`${topic.name}: solved`}><span style={{ width: `${Math.round((solved / topic.total) * 100)}%` }} /></span>
          </div>
          {error && <p className="error" role="alert">{error}</p>}
          <PracticeShare share={share} />
          <div className="px-chips" role="group" aria-label="Level">
            {CHIPS.map(([k, l]) => <button key={k} type="button" className="chip" aria-pressed={level === k} onClick={() => go({ level: k, q: '' })} data-testid={`ap-chip-${k}`}>{l}</button>)}
          </div>
          {q ? (
            <Practice key={q.id} q={q} list={list} passages={passages} answer={answers[q.id]} onRecord={record} index={index} count={shown.length} onMove={(d) => go({ q: shown[index + d]?.id })} share={share} />
          ) : <p className="small muted">No question at this level yet.</p>}
          <details className="ap-all">
            <summary>All questions ({shown.length})</summary>
            <ol className="ap-map" aria-label="Questions">
              {shown.map((x, k) => {
                const a = answers[x.id];
                const state = a ? (a.solved ? 'right' : 'wrong') : undefined;
                return (
                  <li key={x.id}>
                    <button type="button" className="ap-map-btn" data-state={state} aria-current={x.id === q?.id ? 'true' : undefined} onClick={() => go({ q: x.id })} aria-label={`Question ${k + 1}${state === 'right' ? ', solved' : state === 'wrong' ? ', tried' : ''}`}>{k + 1}</button>
                  </li>
                );
              })}
            </ol>
          </details>
        </>
      )}
    </div>
  );
}
