// nm7 Courses: a chapter quiz, opened from the course page's quiz row. 5 questions (content/courses/<course>/quizzes/
// <id>.json: the questions and options only; 15 for a long-format Aptitude chapter quiz, 12 to pass, PR APT-L). "Check my answers" sends them to the server, which marks them (the answer
// key never reaches the browser before that) and replies with each question right or wrong, the right options and a
// short note per question. 4 of 5 right passes; the first pass gives 10 points once. Try again resets the answers.
// A question that names its lesson (Excel, E3: "lesson": id) links Review: <lesson> when it is wrong and the lesson is live.
// PR L7: QuizBody is the quiz itself, also opened inside a lesson from the playlist (ChapterParts.jsx).
import { useEffect, useState } from 'react';
import { Dialog } from '../../../components/ui';
import { IcCheckCircle, IcX } from '../../../components/icons';
import { POINTS_PER_QUIZ, QUIZ_QUESTIONS, loadQuiz, quizSize, submitQuiz } from '../../../lib/lessons/quiz';
import { liveLessons } from '../../../lib/lessons/links';
import { ReviewLesson } from './LessonLinks';

export default function Quiz({ course, quizId, title, t, onClose, onDone }) {
  return (
    <Dialog title={title} onClose={onClose} showTitle wide>
      <QuizBody course={course} quizId={quizId} t={t} onDone={onDone} onClose={onClose} />
    </Dialog>
  );
}

/** The questions, Check my answers, the result, Try again (and Close, when it is in a dialog). */
export function QuizBody({ course, quizId, t, onClose, onDone }) {
  const [quiz, setQuiz] = useState(null);
  const [error, setError] = useState('');
  const [answers, setAnswers] = useState([]);
  const [res, setRes] = useState(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    let on = true;
    loadQuiz(course, quizId).then((q) => on && (q ? setQuiz(q) : setError('This quiz is not here yet.')), () => on && setError('The quiz did not load. Please try again.'));
    return () => { on = false; };
  }, [course, quizId]);
  const all = quiz && quiz.questions.every((_, k) => Number.isInteger(answers[k]));
  const check = async () => {
    if (!all) { setError(long ? t('cx.quizAnswerAllN', { n: size.questions }) : t('cx.quizAnswerAll')); return; }
    setBusy(true); setError('');
    try {
      const r = await submitQuiz(quizId, answers);
      setRes(r);
      onDone?.(r);
    } catch (e) { setError(e.message || 'Something went wrong.'); }
    setBusy(false);
  };
  const again = () => { setAnswers([]); setRes(null); setError(''); };
  const size = quizSize(quizId); // 5 questions (4 to pass), or 15 (12) for a long-format Aptitude chapter quiz
  const long = size.questions !== QUIZ_QUESTIONS;
  const passText = (r) => (long ? t('cx.quizPassN', { r, n: size.questions }) : t('cx.quizPass', { r }));
  const failText = (r) => (long ? t('cx.quizFailN', { r, n: size.questions, p: size.pass }) : t('cx.quizFail', { r }));
  return (
    <div className="stack g16" data-testid="cx-quiz-dialog">
        {!quiz && !error && <p className="small muted">Loading...</p>}
        {quiz && !res && <p className="small muted">{long ? t('cx.quizOpenN', { q: size.questions, p: size.pass, n: POINTS_PER_QUIZ }) : t('cx.quizOpen', { n: POINTS_PER_QUIZ })}</p>}
        {res && (
          <p className={`mcard mcard-tight ${res.passed ? 'cx-quiz-pass' : 'cx-quiz-fail'}`} role="status" data-testid="cx-quiz-result">
            <strong>{res.passed ? passText(res.right) : failText(res.right)}</strong>
            {res.points ? <span className="mchip mchip-accent">{t('cx.points', { n: res.points })}</span> : null}
          </p>
        )}
        {quiz && (
          <ol className="cx-quiz-list">
            {quiz.questions.slice(0, size.questions).map((qq, k) => {
              const right = res ? res.results[k] : null;
              return (
                <li key={k} className="cx-quiz-q" data-testid={`cx-quiz-q${k + 1}`} data-right={right === null ? undefined : String(right)}>
                  <fieldset className="stack g8" disabled={!!res || busy}>
                    <legend className="cx-quiz-legend">
                      <span>{qq.q}</span>
                      {right !== null && (right ? <IcCheckCircle size={18} label="Right" /> : <IcX size={18} label="Wrong" />)}
                    </legend>
                    {qq.code && <pre className="cx-quiz-code">{qq.code}</pre>}
                    {qq.options.map((o, j) => {
                      const isKey = res && res.key[k] === j;
                      const mine = answers[k] === j;
                      return (
                        <label key={j} className="cx-quiz-opt" data-key={isKey || undefined} data-mine={mine || undefined}>
                          <input type="radio" name={`q${k}`} checked={mine} onChange={() => setAnswers((a) => { const n = [...a]; n[k] = j; return n; })} />
                          <span>{o}</span>
                          {res && isKey && <span className="xs cx-quiz-tag">{t('cx.quizRightIs')}</span>}
                          {res && mine && !isKey && <span className="xs cx-quiz-tag">{t('cx.quizYour')}</span>}
                        </label>
                      );
                    })}
                    {res && <span className="small muted">{res.why[k]}</span>}
                    {res && right === false && qq.lesson && <ReviewLesson lesson={liveLessons([qq.lesson])[0]} testid={`cx-quiz-review${k + 1}`} />}
                  </fieldset>
                </li>
              );
            })}
          </ol>
        )}
        {error && <p className="small cx-quiz-err" role="alert">{error}</p>}
        <div className="row g8 wrap">
          {quiz && !res && <button type="button" className="btn btn-ink" disabled={busy} onClick={check} data-testid="cx-quiz-check">{t('cx.quizSubmit')}</button>}
          {res && !res.passed && <button type="button" className="btn btn-ink" onClick={again} data-testid="cx-quiz-again">{t('cx.quizAgain')}</button>}
          {onClose && <button type="button" className="btn btn-outline" onClick={onClose}>{t('cx.quizClose')}</button>}
        </div>
    </div>
  );
}
