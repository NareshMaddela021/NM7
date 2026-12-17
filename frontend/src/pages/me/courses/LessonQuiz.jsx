// nm7 Courses, the lesson Quiz (PR L1; PR L7: inside the lesson, done only at full marks): the lesson's 5 questions
// one at a time (lib/lessons/extras). Pick an option: it says right or not quite and shows the explanation at once; the
// first pick counts. After the 5th, the score, and the page records the attempt (the server marks the answers against
// its own key and keeps every attempt, app/lessons/steps.py). The part is done only when every answer is right; Try
// again starts over. Your attempts lists each one with its score, and Review mistakes shows the questions that one got
// wrong with the right answer and why.
import { useEffect, useReducer, useRef, useState } from 'react';
import { IcArrowRight, IcCheck, IcCheckCircle, IcInfo, IcRefresh, IcX } from '../../../components/icons';
import { quizInit, quizReducer, quizScore } from '../../../lib/lessons/steps';

const when = (ms) => { try { return ms ? new Date(ms).toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' }) : ''; } catch { return ''; } };

/** The wrong questions of one attempt: each with the right answer and why (and my pick, when this visit knows it). */
function Mistakes({ quiz, results, answers, t }) {
  const wrong = quiz.map((it, k) => ({ it, k })).filter(({ k }) => !results[k]);
  if (!wrong.length) return <p className="small muted" data-testid="ls-quiz-nomistakes">No mistakes in this attempt.</p>;
  return (
    <ol className="ls-review" data-testid="ls-quiz-mistakes">
      {wrong.map(({ it, k }) => (
        <li key={it.q} data-right="false">
          <span className="ls-review-q"><IcX size={16} label={t('ls.quizWrong')} />{k + 1}. {it.q}</span>
          {answers && Number.isInteger(answers[k]) && <span className="small muted">Your answer: {it.options[answers[k]]}</span>}
          <span className="small"><strong>{it.options[it.answer]}</strong>. {it.explain}</span>
        </li>
      ))}
    </ol>
  );
}

/** Every attempt (newest first) with its score and Review mistakes. */
function Attempts({ quiz, list, t }) {
  const [open, setOpen] = useState(null);
  if (!list.length) return null;
  return (
    <section className="stack g8" aria-labelledby="ls-quiz-att-h" data-testid="ls-quiz-attempts">
      <h3 className="dx-h" id="ls-quiz-att-h">Your attempts</h3>
      <ol className="ls-attempts">
        {list.map((a, i) => {
          const n = list.length - i;
          const full = a.total > 0 && a.right === a.total;
          return (
            <li key={`${n}-${a.at || i}`} data-full={full || undefined} data-testid={`ls-quiz-attempt-${n}`}>
              <span className="ls-attempt-line">
                {full ? <IcCheckCircle size={16} label="Full marks" /> : <IcInfo size={16} />}
                <strong>Attempt {n}</strong>
                <span data-testid={`ls-quiz-attempt-${n}-score`}>{a.right} of {a.total}</span>
                {a.at ? <span className="xs muted">{when(a.at)}</span> : null}
                {!full && (
                  <button type="button" className="btn btn-ghost btn-sm" aria-expanded={open === n} onClick={() => setOpen(open === n ? null : n)} data-testid={`ls-quiz-review-${n}`}>
                    {open === n ? 'Hide mistakes' : 'Review mistakes'}
                  </button>
                )}
              </span>
              {open === n && <Mistakes quiz={quiz} results={a.results} answers={a.answers} t={t} />}
            </li>
          );
        })}
      </ol>
    </section>
  );
}

export default function LessonQuiz({ quiz, t, onFinished, attempts: saved = [], done = false }) {
  const [s, dispatch] = useReducer(quizReducer(quiz), undefined, quizInit);
  const [mine, setMine] = useState([]); // attempts made on this visit, with my answers (newest last)
  const score = quizScore(quiz, s.answers);
  const sent = useRef(false);
  const finished = s.at >= quiz.length;
  useEffect(() => {
    if (finished && score.finished && !sent.current) {
      sent.current = true;
      const results = quiz.map((it, k) => s.answers[k] === it.answer);
      setMine((m) => [...m, { at: Date.now(), right: score.right, total: score.total, results, answers: s.answers }]);
      onFinished?.(s.answers);
    }
  }, [finished, score.finished]); // eslint-disable-line react-hooks/exhaustive-deps
  const again = () => { sent.current = false; dispatch({ type: 'again' }); };
  // the saved attempts, then this visit's (the server's copy of a visit's attempt may arrive too: kept once)
  const known = (Array.isArray(saved) ? saved : []).filter((a) => !mine.some((m) => Math.abs((m.at || 0) - (a.at || 0)) < 60000 && m.right === a.right));
  const list = [...known, ...mine].reverse();
  const full = score.right === score.total;
  if (finished) {
    return (
      <section className="mcard ls-quiz" aria-labelledby="ls-quiz-h" data-testid="ls-quiz">
        <h2 className="mcard-title" id="ls-quiz-h">{t('ls.quizH')}</h2>
        <p className="ls-score" role="status" data-testid="ls-quiz-score"><strong>{t('ls.quizScore', { r: score.right, n: score.total })}</strong></p>
        {full
          ? <p className="cx-feedback cx-feedback-right" data-testid="ls-quiz-full"><IcCheckCircle size={18} /><span><strong>Full marks.</strong> This part is done.</span></p>
          : <p className="cx-feedback cx-feedback-hint" data-testid="ls-quiz-notyet"><IcInfo size={18} /><span><strong>Not yet.</strong> Get every answer right to finish this part. Review your mistakes, then try again.</span></p>}
        <Mistakes quiz={quiz} results={quiz.map((it, k) => s.answers[k] === it.answer)} answers={s.answers} t={t} />
        <div className="cx-controls"><button type="button" className={`btn ${full ? 'btn-outline' : 'btn-ink'}`} onClick={again} data-testid="ls-quiz-again"><IcRefresh size={16} />{t('ls.quizAgain')}</button></div>
        <Attempts quiz={quiz} list={list} t={t} />
      </section>
    );
  }
  const it = quiz[s.at];
  const picked = s.answers[s.at];
  const answered = picked !== undefined;
  const right = answered && picked === it.answer;
  return (
    <section className="mcard ls-quiz" aria-labelledby="ls-quiz-h" data-testid="ls-quiz">
      <div className="ls-head">
        <h2 className="mcard-title" id="ls-quiz-h">{t('ls.quizH')}</h2>
        <span className="small muted" data-testid="ls-quiz-of">{t('ls.quizOf', { n: s.at + 1, m: quiz.length })}</span>
      </div>
      {s.at === 0 && !answered && <p className="small muted" data-testid="ls-quiz-rule">{done ? 'You finished this quiz with full marks. Take it again any time.' : 'Get every answer right to finish this part. You can try as many times as you like.'}</p>}
      <div className="cx-guess">
        <strong className="cx-guess-q" data-testid="ls-quiz-q">{it.q}</strong>
        <div className="cx-options ls-options" role="group" aria-label={it.q}>
          {it.options.map((o, k) => {
            const state = answered && (k === it.answer ? 'right' : k === picked ? 'wrong' : '');
            return (
              <button key={o} type="button" className="cx-option" data-state={state || undefined} aria-pressed={k === picked} disabled={answered}
                onClick={() => dispatch({ type: 'answer', option: k })} data-testid={`ls-opt-${k}`}>
                {state === 'right' && <IcCheck size={16} />}{state === 'wrong' && <IcX size={16} />}{o}
              </button>
            );
          })}
        </div>
        {answered && (
          <p className={`cx-feedback cx-feedback-${right ? 'right' : 'wrong'}`} role="status" data-testid="ls-quiz-explain">
            {right ? <IcCheckCircle size={18} /> : <IcX size={18} />}
            <span><strong>{right ? t('ls.quizRight') : t('ls.quizWrong')}.</strong> {it.explain}</span>
          </p>
        )}
      </div>
      <div className="cx-controls">
        <button type="button" className="btn btn-ink cx-next" disabled={!answered} onClick={() => dispatch({ type: 'next' })} data-testid="ls-quiz-next">
          {s.at === quiz.length - 1 ? t('ls.quizSee') : t('ls.quizNext')}<IcArrowRight size={16} />
        </button>
      </div>
      <Attempts quiz={quiz} list={list} t={t} />
    </section>
  );
}
