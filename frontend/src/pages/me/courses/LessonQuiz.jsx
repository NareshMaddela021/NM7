// nm7 Courses, step 4 Quiz (PR L1): the lesson's 5 questions one at a time (lib/lessons/extras). Pick an option: it
// says right or not quite and shows the explanation at once; the first pick counts. After the 5th, the score, and the
// page records the step (the server marks the answers against its own key, app/lessons/steps.py). The step is done
// once all 5 are answered, whatever the score; Try again starts over for a better one.
import { useEffect, useReducer, useRef } from 'react';
import { IcArrowRight, IcCheck, IcCheckCircle, IcRefresh, IcX } from '../../../components/icons';
import { quizInit, quizReducer, quizScore } from '../../../lib/lessons/steps';

export default function LessonQuiz({ quiz, t, onFinished, best }) {
  const [s, dispatch] = useReducer(quizReducer(quiz), undefined, quizInit);
  const score = quizScore(quiz, s.answers);
  const sent = useRef(false);
  const finished = s.at >= quiz.length;
  useEffect(() => {
    if (finished && score.finished && !sent.current) { sent.current = true; onFinished?.(s.answers); }
  }, [finished, score.finished]); // eslint-disable-line react-hooks/exhaustive-deps
  const again = () => { sent.current = false; dispatch({ type: 'again' }); };
  if (finished) {
    return (
      <section className="mcard ls-quiz" aria-labelledby="ls-quiz-h" data-testid="ls-quiz">
        <h2 className="mcard-title" id="ls-quiz-h">{t('ls.quizH')}</h2>
        <p className="ls-score" role="status" data-testid="ls-quiz-score"><strong>{t('ls.quizScore', { r: score.right, n: score.total })}</strong></p>
        {best ? <p className="small muted" data-testid="ls-quiz-best">{t('ls.quizBest', { r: Math.max(best, score.right), n: score.total })}</p> : null}
        <p className="small muted">{t('ls.quizDoneNote')}</p>
        <ol className="ls-review">
          {quiz.map((it, k) => {
            const ok = s.answers[k] === it.answer;
            return (
              <li key={it.q} data-right={String(ok)}>
                <span className="ls-review-q">{ok ? <IcCheckCircle size={16} label={t('ls.quizRight')} /> : <IcX size={16} label={t('ls.quizWrong')} />}{it.q}</span>
                <span className="small"><strong>{it.options[it.answer]}</strong>. {it.explain}</span>
              </li>
            );
          })}
        </ol>
        <div className="cx-controls"><button type="button" className="btn btn-outline" onClick={again} data-testid="ls-quiz-again"><IcRefresh size={16} />{t('ls.quizAgain')}</button></div>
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
    </section>
  );
}
