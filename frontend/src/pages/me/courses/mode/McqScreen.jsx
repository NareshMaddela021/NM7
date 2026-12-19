// SQL course mode (PR CM1), screen c) MCQ practice: the instructions card (how many questions, multiple choice, +1 for
// each right answer and no negative marks, every answer right to complete), Start practice, then the questions on the
// page; Submit marks them; Try again starts over. Right of it (under it on a phone), the Attempts panel once there is
// an attempt: each attempt's number, date, Completed or Needs improvement, a score bar, the passing score, Correct /
// Wrong / Unanswered and Review mistakes. A lesson's quiz is marked on the server against its key (it keeps every
// attempt and counts the part only at full marks); the Start here Quick check is marked and kept in this browser.
// Plan SQL-COURSE-FIX (E16): after a submit each question shows only right or wrong; the right options and the
// explanations are shown (there and in Review mistakes) only after a pass or after REVEAL_AFTER attempts. A lesson's
// answer key is not in the course's lesson files on the live site: it comes from the server then (quiz.reveal).
import { useState } from 'react';
import { IcArrowRight, IcChevronRight } from '../../../../components/icons';
import { LIVE } from '../../../../services/http';
import { addQuizAttempt, markStart, useLocalCourse } from './localStore';

/** The Start here Quick check: 5 beginner questions (CM3 may give its own as item.questions). Never a JOIN. */
export const QUICK_CHECK = [
  { q: 'What is SQL used for?', options: ['Drawing pictures', 'Asking a database for the data you need', 'Sending emails', 'Making phone calls'], answer: 1, explain: 'SQL is the language for asking a database questions, like "which orders are pending?".' },
  { q: 'Where does a food delivery app keep your orders?', options: ['In a database', 'Only on your phone screen', 'In a text message', 'Nowhere, it forgets them'], answer: 0, explain: 'Apps keep orders, customers and riders in a database, so they can look them up later.' },
  { q: 'A table in a database has...', options: ['Pages and chapters', 'Rows and columns', 'Only one number', 'Folders and files'], answer: 1, explain: 'A table is like a sheet: each row is one record and each column is one detail about it.' },
  { q: 'What does SELECT do?', options: ['Deletes a table', 'Picks the columns you want to see', 'Turns off the database', 'Makes a backup'], answer: 1, explain: 'SELECT says which columns to show, for example SELECT name FROM students.' },
  { q: 'Why is SQL worth learning for your career?', options: ['It is only used in games', 'Many jobs and placement tests ask for it', 'It is never used any more', 'Only teachers use it'], answer: 1, explain: 'Data analysts, developers and testers use SQL, and placement tests often include it.' },
];

const when = (ms) => { try { return ms ? new Date(ms).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' }) : ''; } catch { return ''; } };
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

/** E16: the right options and explanations are shown after a pass or after this many attempts. */
export const REVEAL_AFTER = 3;
const passedIn = (list) => list.some((a) => a.total > 0 && a.right >= a.total);
/** Marked here (the Quick check, the preview build): { key, why } once they may be shown, else null. */
export const localReveal = (questions, attempts) => ((passedIn(attempts) || attempts.length >= REVEAL_AFTER)
  ? { key: questions.map((it) => it.answer), why: questions.map((it) => it.explain || '') } : null);
/** The questions with their right option and explanation, from a reveal ({ key, why }). */
const withKey = (questions, reveal) => questions.map((it, k) => ({ ...it, answer: reveal.key[k], explain: reveal.why?.[k] || '' }));
const LATER = `The right answers and explanations show after you get all of them right or after ${REVEAL_AFTER} attempts.`;

function Attempts({ list, questions, done, reveal }) {
  const [open, setOpen] = useState(null);
  const total = questions.length;
  const shown = reveal ? withKey(questions, reveal) : null;
  // nothing to show before the first attempt (only "Completed earlier": done before attempts were kept)
  if (!list.length && !done) return null;
  return (
    <aside className="cm-attempts" aria-labelledby="cm-att-h" data-testid="cm-attempts">
      <h2 className="cm-att-h" id="cm-att-h">Attempts</h2>
      {!list.length && done && <p className="cm-att cm-att-earlier" data-testid="cm-att-earlier"><span className="cm-pill cm-pill-g">Completed earlier</span></p>}
      <ol className="cm-att-list">
        {list.map((a, i) => {
          const n = list.length - i;
          const c = attemptCounts(a, total);
          const full = c.total > 0 && c.right === c.total;
          const wrong = questions.map((it, k) => ({ it: shown ? shown[k] : it, k })).filter(({ k }) => !a.results?.[k]);
          return (
            <li key={`${n}-${a.at || i}`} className="cm-att" data-full={full || undefined} data-testid={`cm-att-${n}`}>
              <div className="cm-atth">
                <div className="cm-att-top">
                  <strong>Attempt {String(n).padStart(2, '0')}</strong>
                  <span className={`cm-pill ${full ? 'cm-pill-g' : 'cm-pill-a'}`} data-testid={`cm-att-${n}-state`}>{full ? 'Completed' : 'Needs improvement'}</span>
                </div>
                <div className="cm-att-date">{when(a.at)}</div>
                <div className="cm-sc">
                  <div className="cm-sc-l">Your score</div>
                  <div className="cm-sc-row"><span data-testid={`cm-att-${n}-score`}><b>{c.right}</b>/{c.total}</span><span className="cm-sc-pass">Passing score ({total})</span></div>
                  <div className="cm-sbar" aria-hidden="true"><i style={{ width: `${c.total ? (c.right / c.total) * 100 : 0}%`, ...(full ? { background: '#16a34a' } : {}) }} /></div>
                </div>
              </div>
              <div className="cm-cwu">
                <div><b className="cm-ok">{c.right}</b>Correct</div>
                <div><b className="cm-no">{c.wrong}</b>Wrong</div>
                <div><b>{c.unanswered}</b>Unanswered</div>
              </div>
              {!full && <button type="button" className="cm-rev" aria-expanded={open === n} onClick={() => setOpen(open === n ? null : n)} data-testid={`cm-att-${n}-review`}>{open === n ? 'Hide mistakes' : 'Review mistakes'}<IcChevronRight size={13} /></button>}
              {open === n && (
                <ol className="cm-mistakes" data-testid={`cm-att-${n}-mistakes`}>
                  {wrong.map(({ it, k }) => <li key={it.q}><span>{k + 1}. {it.q}</span>{shown && <span className="small"><strong>{it.options[it.answer]}</strong>. {it.explain}</span>}</li>)}
                  {!shown && <li className="small cm-mut" data-testid={`cm-att-${n}-later`}>{LATER}</li>}
                </ol>
              )}
            </li>
          );
        })}
      </ol>
    </aside>
  );
}

/** The practice itself: instructions, Start practice, the questions, Submit answers, right or wrong per question,
 *  Try again. onSubmit(answers) marks them: -> { right, total, results } (null when it could not be marked). reveal:
 *  { key, why } once the answers may be shown (E16), else null. */
export function McqPractice({ questions, attempts, onSubmit, done, reveal = null, need: needIn = 0 }) {
  const [stage, setStage] = useState('intro'); // intro | answering | marked
  const [answers, setAnswers] = useState([]);
  const [marked, setMarked] = useState(null);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  const total = questions.length;
  const need = needIn || total; // right answers to pass (all, except the DSA quick check's pass mark)
  const shown = reveal ? withKey(questions, reveal) : null;
  const start = () => { setAnswers([]); setMarked(null); setFailed(false); setStage('answering'); };
  const submit = async () => {
    const full = Array.from({ length: total }, (_, k) => (Number.isInteger(answers[k]) ? answers[k] : -1));
    setBusy(true); setFailed(false);
    const m = await onSubmit(full);
    setBusy(false);
    if (!m || !Array.isArray(m.results)) { setFailed(true); return; }
    setMarked({ ...m, answers: full });
    setStage('marked');
  };
  const allRight = marked && marked.right >= Math.min(need, marked.total);
  return (
    <div className="cm-mcq" data-testid="cm-mcq">
      <div className="cm-mcq-main">
        <section className="cm-card cm-instr" data-testid="cm-mcq-intro">
          <h2 className="cm-h2">Instructions</h2>
          <ol>
            <li><b>Number of questions:</b> <span data-testid="cm-mcq-count">{total}</span></li>
            <li><b>Type:</b> multiple choice</li>
            <li><b>Marking:</b> each correct answer gets +1. No negative marks.</li>
            <li>{need >= total ? <>You must answer <b>all {total} correctly</b> to complete this practice.</> : <>Answer <b>at least {need} of {total} correctly</b> to pass.</>}</li>
          </ol>
          {done && stage === 'intro' && <p className="cm-ok cm-center" data-testid="cm-mcq-done">Completed. You can practise again any time.</p>}
          {stage === 'intro' && <div className="cm-center"><button type="button" className="cm-btn cm-btn-p" onClick={start} data-testid="cm-mcq-start">Start practice<IcArrowRight size={15} /></button></div>}
        </section>
        {stage !== 'intro' && (
          <section className="cm-card">
            <ol className="cm-questions">
              {questions.map((it, k) => {
                const picked = (marked?.answers || answers)[k];
                const right = marked ? !!marked.results[k] : null;
                const key = marked && shown ? shown[k].answer : null; // the right option, once it may be shown
                const opClass = (j) => {
                  if (!marked) return '';
                  if (j === key || (right && picked === j)) return ' cm-op-ok';
                  return picked === j ? ' cm-op-no' : '';
                };
                return (
                  <li key={it.q} className="cm-q" data-right={right === null ? undefined : String(right)} data-testid={`cm-q-${k + 1}`}>
                    <b className="cm-qtext">{k + 1}. {it.q}</b>
                    <div className="cm-options" role="radiogroup" aria-label={`Question ${k + 1}`}>
                      {it.options.map((o, j) => (
                        <label key={o} className={`cm-op${opClass(j)}`} data-picked={picked === j || undefined} data-answer={j === key ? 'true' : undefined}>
                          <input type="radio" name={`cm-q-${k}`} checked={picked === j} disabled={!!marked} onChange={() => setAnswers((a) => { const n = [...a]; n[k] = j; return n; })} data-testid={`cm-q-${k + 1}-${j}`} />
                          {o}
                        </label>
                      ))}
                    </div>
                    {marked && (
                      <div className={`cm-explain ${right ? 'cm-ok' : 'cm-no'}`} data-testid={`cm-q-${k + 1}-explain`}>
                        {right ? 'Right.' : picked >= 0 ? 'Not right.' : 'Not answered.'}
                        {shown && !right && ` The answer is ${it.options[key]}.`}
                        {shown && shown[k].explain && <span className="cm-mut"> {shown[k].explain}</span>}
                      </div>
                    )}
                  </li>
                );
              })}
            </ol>
            <div className="cm-mcq-actions" aria-live="polite">
              {stage === 'marked' && <span className={allRight ? 'cm-ok' : 'cm-no'} data-testid="cm-mcq-result">{marked.right} of {marked.total} correct. {allRight ? (need >= total ? 'This practice is complete.' : 'You passed.') : need >= total ? 'Answer all correctly to complete it.' : `Get at least ${need} right to pass.`}</span>}
              {stage === 'marked' && !allRight && !shown && <span className="cm-mut small cm-mcq-later" data-testid="cm-mcq-later">{LATER}</span>}
              {failed && <span className="cm-no" role="alert" data-testid="cm-mcq-failed">Your answers could not be sent. Please try again.</span>}
              {stage === 'answering'
                ? <button type="button" className="cm-btn cm-btn-p" onClick={submit} disabled={busy} data-testid="cm-mcq-submit">Submit answers</button>
                : <button type="button" className="cm-btn" onClick={start} data-testid="cm-mcq-again">Try again</button>}
            </div>
          </section>
        )}
      </div>
      <Attempts list={[...attempts].reverse()} questions={questions} done={done} reveal={reveal} />
    </div>
  );
}

/** Each question's answer is in the lesson file (the preview build, tests): it can be marked here. */
const hasKey = (questions) => questions.every((it) => Number.isInteger(it.answer));

export default function McqScreen({ item, lr, done }) {
  const local = useLocalCourse();
  const [visit, setVisit] = useState({}); // this visit's answers by attempt number (for Unanswered)
  if (item.kind === 'start') {
    const questions = Array.isArray(item.questions) && item.questions.length ? item.questions : QUICK_CHECK;
    const list = local.quiz[item.startId] || [];
    return (
      <McqPractice questions={questions} attempts={list} done={done} reveal={localReveal(questions, list)}
        onSubmit={async (answers) => {
          const m = markAnswers(questions, answers);
          addQuizAttempt(item.startId, { ...m, answers });
          if (m.right === m.total) markStart(item.startId);
          return m;
        }} />
    );
  }
  if (lr?.data === undefined) return <div className="cm-wait" aria-busy="true" />;
  const quiz = lr.data?.extras?.quiz;
  if (!lr.data?.lesson || !Array.isArray(quiz) || !quiz.length) return <div className="cm-card cm-reading" role="status" data-testid="cm-soon">The MCQ practice for this lesson is coming soon.</div>;
  const saved = lr.state?.quiz?.attempts || [];
  const attempts = saved.map((a, i) => (visit[i + 1] ? { ...a, answers: visit[i + 1] } : a));
  // the server's reveal (E16); a lesson file that still has its key (the preview build) follows the same rule here
  const reveal = lr.state?.quiz?.reveal || (hasKey(quiz) && !LIVE ? localReveal(quiz, saved) : null);
  return (
    <McqPractice questions={quiz} attempts={attempts} done={done} reveal={reveal}
      onSubmit={async (answers) => {
        const r = await lr.record('quiz', { answers }, hasKey(quiz) && !LIVE ? markAnswers(quiz, answers) : null);
        const m = r?.marked || (r?.quiz?.attempts?.length ? r.quiz.attempts[r.quiz.attempts.length - 1] : null); // the preview: its last attempt
        if (!m || r?.error) return null;
        const n = r?.quiz?.attempts?.length || saved.length + 1;
        setVisit((v) => ({ ...v, [n]: answers }));
        return m;
      }} />
  );
}
