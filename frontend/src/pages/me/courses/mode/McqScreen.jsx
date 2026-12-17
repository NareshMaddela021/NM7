// SQL course mode (PR CM1), screen c) MCQ practice: the instructions card (how many questions, multiple choice, +1 for
// each right answer and no negative marks, every answer right to complete), Start practice, then the questions on the
// page; Submit marks them and shows each one's explanation; Try again starts over. Right of it (under it on a phone),
// the Attempts panel: each attempt's number, date, Completed or Needs improvement, a score bar, the passing score,
// Correct / Wrong / Unanswered and Review mistakes. A lesson's quiz is recorded for the account as on the lesson page
// (the server marks it against its key, keeps every attempt and counts the part only at full marks); the Start here
// Quick check is kept in this browser (localStore.js).
import { useState } from 'react';
import { IcCheck, IcCheckCircle, IcInfo, IcRefresh, IcX } from '../../../../components/icons';
import { addQuizAttempt, markStart, useLocalCourse } from './localStore';

/** The Start here Quick check: 5 beginner questions (CM3 may give its own as item.questions). Never a JOIN. */
export const QUICK_CHECK = [
  { q: 'What is SQL used for?', options: ['Drawing pictures', 'Asking a database for the data you need', 'Sending emails', 'Making phone calls'], answer: 1, explain: 'SQL is the language for asking a database questions, like "which orders are pending?".' },
  { q: 'Where does a food delivery app keep your orders?', options: ['In a database', 'Only on your phone screen', 'In a text message', 'Nowhere, it forgets them'], answer: 0, explain: 'Apps keep orders, customers and riders in a database, so they can look them up later.' },
  { q: 'A table in a database has...', options: ['Pages and chapters', 'Rows and columns', 'Only one number', 'Folders and files'], answer: 1, explain: 'A table is like a sheet: each row is one record and each column is one detail about it.' },
  { q: 'What does SELECT do?', options: ['Deletes a table', 'Picks the columns you want to see', 'Turns off the database', 'Makes a backup'], answer: 1, explain: 'SELECT says which columns to show, for example SELECT name FROM students.' },
  { q: 'Why is SQL worth learning for your career?', options: ['It is only used in games', 'Many jobs and placement tests ask for it', 'It is never used any more', 'Only teachers use it'], answer: 1, explain: 'Data analysts, developers and testers use SQL, and placement tests often include it.' },
];

const when = (ms) => { try { return ms ? new Date(ms).toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' }) : ''; } catch { return ''; } };
/** { right, wrong, unanswered, total } of one attempt (answers: -1 or missing for a question left out). */
export function attemptCounts(attempt, total) {
  const results = attempt.results || [];
  const answers = attempt.answers || null;
  const unanswered = answers ? Array.from({ length: total }, (_, k) => answers[k]).filter((a) => !Number.isInteger(a) || a < 0).length : 0;
  const right = Number.isFinite(attempt.right) ? attempt.right : results.filter(Boolean).length;
  return { right, wrong: Math.max(0, total - right - unanswered), unanswered, total };
}
/** Mark answers against the questions: { right, total, results }. */
export const markAnswers = (questions, answers) => {
  const results = questions.map((it, k) => answers[k] === it.answer);
  return { right: results.filter(Boolean).length, total: questions.length, results };
};

function Attempts({ list, questions }) {
  const [open, setOpen] = useState(null);
  const total = questions.length;
  return (
    <aside className="cm-attempts" aria-labelledby="cm-att-h" data-testid="cm-attempts">
      <h2 className="cm-h2" id="cm-att-h">Attempts</h2>
      {!list.length && <p className="small muted" data-testid="cm-att-none">No attempts yet. Your attempts and scores will show here.</p>}
      <ol className="cm-att-list">
        {list.map((a, i) => {
          const n = list.length - i;
          const c = attemptCounts(a, total);
          const full = c.total > 0 && c.right === c.total;
          const wrong = questions.map((it, k) => ({ it, k })).filter(({ k }) => !a.results?.[k]);
          return (
            <li key={`${n}-${a.at || i}`} className="cm-att" data-full={full || undefined} data-testid={`cm-att-${n}`}>
              <div className="cm-att-top">
                <strong>Attempt {n}</strong>
                <span className="xs muted">{when(a.at)}</span>
                <span className={`cm-att-state ${full ? 'ok' : 'bad'}`} data-testid={`cm-att-${n}-state`}>{full ? 'Completed' : 'Needs improvement'}</span>
              </div>
              <div className="cm-att-score"><span className="cm-scorebar" aria-hidden="true"><span style={{ width: `${c.total ? (c.right / c.total) * 100 : 0}%` }} /></span><span data-testid={`cm-att-${n}-score`}>{c.right}/{c.total}</span></div>
              <span className="xs muted">Passing score: {total}/{total}</span>
              <span className="cm-att-counts small"><span className="ok">Correct {c.right}</span><span className="bad">Wrong {c.wrong}</span><span>Unanswered {c.unanswered}</span></span>
              {!full && (
                <button type="button" className="btn btn-ghost btn-sm" aria-expanded={open === n} onClick={() => setOpen(open === n ? null : n)} data-testid={`cm-att-${n}-review`}>{open === n ? 'Hide mistakes' : 'Review mistakes'}</button>
              )}
              {open === n && (
                <ol className="cm-mistakes" data-testid={`cm-att-${n}-mistakes`}>
                  {wrong.map(({ it, k }) => <li key={it.q}><span>{k + 1}. {it.q}</span><span className="small"><strong>{it.options[it.answer]}</strong>. {it.explain}</span></li>)}
                </ol>
              )}
            </li>
          );
        })}
      </ol>
    </aside>
  );
}

/** The practice itself: instructions, Start practice, the questions, Submit, explanations, Try again. */
export function McqPractice({ questions, attempts, onSubmit, done }) {
  const [stage, setStage] = useState('intro'); // intro | answering | marked
  const [answers, setAnswers] = useState([]);
  const [marked, setMarked] = useState(null);
  const [busy, setBusy] = useState(false);
  const total = questions.length;
  const start = () => { setAnswers([]); setMarked(null); setStage('answering'); };
  const submit = async () => {
    const full = Array.from({ length: total }, (_, k) => (Number.isInteger(answers[k]) ? answers[k] : -1));
    setBusy(true);
    const m = markAnswers(questions, full);
    setMarked({ ...m, answers: full });
    setStage('marked');
    await onSubmit(full, m);
    setBusy(false);
  };
  const allRight = marked && marked.right === marked.total;
  return (
    <div className="cm-mcq" data-testid="cm-mcq">
      <div className="cm-mcq-main">
        <section className="cm-card cm-instructions" data-testid="cm-mcq-intro">
          <h2 className="cm-h2">Instructions</h2>
          <ul className="cm-rules">
            <li data-testid="cm-mcq-count">{total} questions</li>
            <li>Multiple choice: one right answer each</li>
            <li>+1 for each right answer, no negative marks</li>
            <li>Get every answer right to complete this part</li>
          </ul>
          {done && <p className="cx-feedback cx-feedback-right" data-testid="cm-mcq-done"><IcCheckCircle size={16} /><span>Completed. You can practise again any time.</span></p>}
          {stage === 'intro' && <button type="button" className="btn btn-signal" onClick={start} data-testid="cm-mcq-start">Start practice</button>}
        </section>
        {stage !== 'intro' && (
          <ol className="cm-questions">
            {questions.map((it, k) => {
              const picked = (marked?.answers || answers)[k];
              const right = marked ? marked.results[k] : null;
              return (
                <li key={it.q} className="cm-card cm-question" data-right={right === null ? undefined : String(right)} data-testid={`cm-q-${k + 1}`}>
                  <span className="cm-qtext"><strong>{k + 1}.</strong> {it.q}</span>
                  <div className="cm-options" role="radiogroup" aria-label={`Question ${k + 1}`}>
                    {it.options.map((o, j) => (
                      <label key={o} className="cm-option" data-picked={picked === j || undefined} data-answer={marked && j === it.answer ? 'true' : undefined}>
                        <input type="radio" name={`cm-q-${k}`} checked={picked === j} disabled={!!marked} onChange={() => setAnswers((a) => { const n = [...a]; n[k] = j; return n; })} data-testid={`cm-q-${k + 1}-${j}`} />
                        <span>{o}</span>
                      </label>
                    ))}
                  </div>
                  {marked && (
                    <p className={`cm-explain ${right ? 'ok' : 'bad'}`} data-testid={`cm-q-${k + 1}-explain`}>
                      {right ? <IcCheck size={15} label="Right" /> : <IcX size={15} label="Wrong" />}
                      <span>{right ? 'Right.' : picked >= 0 ? `Not quite. The answer is ${it.options[it.answer]}.` : `Not answered. The answer is ${it.options[it.answer]}.`} {it.explain}</span>
                    </p>
                  )}
                </li>
              );
            })}
          </ol>
        )}
        {stage === 'answering' && <div className="cm-mcq-actions"><button type="button" className="btn btn-signal" onClick={submit} disabled={busy} data-testid="cm-mcq-submit">Submit</button><span className="small muted">{answers.filter(Number.isInteger).length} of {total} answered</span></div>}
        {stage === 'marked' && (
          <div className="cm-mcq-actions" aria-live="polite">
            <p className={`cx-feedback ${allRight ? 'cx-feedback-right' : 'cx-feedback-hint'}`} data-testid="cm-mcq-result">
              {allRight ? <IcCheckCircle size={16} /> : <IcInfo size={16} />}
              <span><strong>{marked.right} of {marked.total}.</strong> {allRight ? 'Every answer right: this part is complete.' : 'Get every answer right to complete this part. Read the explanations and try again.'}</span>
            </p>
            <button type="button" className="btn btn-outline" onClick={start} data-testid="cm-mcq-again"><IcRefresh size={16} />Try again</button>
          </div>
        )}
      </div>
      <Attempts list={[...attempts].reverse()} questions={questions} />
    </div>
  );
}

export default function McqScreen({ item, lr, done }) {
  const local = useLocalCourse();
  const [visit, setVisit] = useState({}); // this visit's answers by attempt number (for Unanswered)
  if (item.kind === 'start') {
    const questions = Array.isArray(item.questions) && item.questions.length ? item.questions : QUICK_CHECK;
    const list = local.quiz[item.startId] || [];
    return (
      <McqPractice questions={questions} attempts={list} done={done}
        onSubmit={async (answers, m) => { addQuizAttempt(item.startId, { ...m, answers }); if (m.right === m.total) markStart(item.startId); }} />
    );
  }
  if (lr?.data === undefined) return <div className="cm-wait" aria-busy="true" />;
  const quiz = lr.data?.extras?.quiz;
  if (!lr.data?.lesson || !Array.isArray(quiz) || !quiz.length) return <div className="cm-card cm-reading" role="status" data-testid="cm-soon">The MCQ practice for this lesson is coming soon.</div>;
  const saved = lr.state?.quiz?.attempts || [];
  const attempts = saved.map((a, i) => (visit[i + 1] ? { ...a, answers: visit[i + 1] } : a));
  return (
    <McqPractice questions={quiz} attempts={attempts} done={done}
      onSubmit={async (answers, m) => {
        const r = await lr.record('quiz', { answers }, m);
        const n = r?.quiz?.attempts?.length || saved.length + 1;
        setVisit((v) => ({ ...v, [n]: answers }));
      }} />
  );
}
