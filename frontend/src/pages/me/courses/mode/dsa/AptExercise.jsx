// Aptitude course (PR APT-L), one practice question or the assignment: a test question with its equations, answered
// by picking one option ("type": "choice") or typing a number ("type": "number"). Check marks it here
// (lib/aptitudecourse/answer.js) and sends the answer to the server, which marks it again
// (app/lessons/aptitudecourse.py); then the full worked solution shows, step by step, with the speed trick where the
// question has one. A wrong answer can be tried again; Practice questions complete once all 10 are right.
// Part 2: a question may also have a reading passage, tables, charts and figures (`visuals`), a figure per option
// (`optionFigs`) and a figure with its solution (`solutionVisual`); they are drawn by AptVisual, loaded only when a
// question has one.
import { Suspense, lazy, useState } from 'react';
import { Link } from 'react-router-dom';
import { answerText, isRight } from '../../../../../lib/aptitudecourse/answer';
import { lazyRetry } from '../../../../../lib/chunks';
import '../../../../../styles/aptitude-course.css';

const AptVisuals = lazy(lazyRetry(() => import('../../apt/AptVisual')));
const OptionFigure = lazy(lazyRetry(() => import('../../apt/AptVisual').then((m) => ({ default: m.Figure }))));
const Wait = () => <span className="cm-wait" aria-busy="true" />;

export default function AptExercise({ q, back, prev, next, solved = false, onResult }) {
  const [pick, setPick] = useState(null);
  const [text, setText] = useState('');
  const [res, setRes] = useState(null); // null | 'right' | 'wrong'
  const [hint, setHint] = useState(false);
  const given = q.type === 'choice' ? pick : text;
  const empty = q.type === 'choice' ? pick === null : !text.trim();
  const check = async (e) => {
    e?.preventDefault();
    if (empty) return;
    const ok = isRight(q, given);
    setRes(ok ? 'right' : 'wrong');
    await onResult?.({ lang: 'aptitude', passed: ok, passedTests: ok ? 1 : 0, totalTests: 1, answer: answerText(q, given) });
  };
  const again = () => { setRes(null); setPick(null); setText(''); };
  const locked = res !== null;
  return (
    <div className="cm-card cm-read" data-testid="apt-exercise">
      <nav className="py-ex-nav">
        {back && <Link to={back.path} className="cm-textbtn" data-testid="apt-ex-back">{back.title}</Link>}
        <span className="py-ex-pn">
          {prev && <Link to={prev.path} className="cm-btn" data-testid="apt-ex-prev">Previous</Link>}
          {next && <Link to={next.path} className="cm-btn" data-testid="apt-ex-next">Next</Link>}
        </span>
      </nav>
      <p className="cm-mut cm-small">{q.display} · {q.level}{solved || res === 'right' ? ' · Solved' : ''}</p>
      <h1>{q.title}</h1>
      <p className="cm-task">{q.prompt}</p>
      {q.passage && <div className="apt-passage" data-testid="apt-passage">{q.passage}</div>}
      {q.equations?.length > 0 && <div className="apt-eqs" data-testid="apt-eqs">{q.equations.map((x) => <span key={x}>{x}</span>)}</div>}
      {q.visuals?.length > 0 && <Suspense fallback={<Wait />}><AptVisuals list={q.visuals} /></Suspense>}
      <form onSubmit={check}>
        {q.type === 'choice' ? (
          <fieldset className={q.optionFigs ? 'py-options apt-figopts' : 'py-options'} data-testid="apt-options">
            <legend className="cm-mut cm-small">Pick one answer</legend>
            {q.options.map((o, k) => (
              <label key={o} className="cm-mcq-opt" data-state={locked ? (k === q.answer && res === 'right' ? 'right' : pick === k && res === 'wrong' ? 'wrong' : undefined) : undefined}>
                <input type="radio" name={`apt-${q.id}`} checked={pick === k} disabled={locked} onChange={() => setPick(k)} data-testid={`apt-opt-${k}`} />
                <span>{o}</span>
                {q.optionFigs?.[k] && <Suspense fallback={<Wait />}><span className="apt-figopt"><OptionFigure fig={q.optionFigs[k]} label={o} inline testid={`apt-optfig-${k}`} /></span></Suspense>}
              </label>
            ))}
          </fieldset>
        ) : (
          <label className="apt-num">
            <span className="cm-mut cm-small">Your answer (a number, like 12, -3 or 5/2)</span>
            <input type="text" inputMode="decimal" autoComplete="off" value={text} disabled={locked} onChange={(e) => setText(e.target.value)} data-testid="apt-num" />
          </label>
        )}
        <div className="cm-mcq-actions">
          {q.hint && <button type="button" className="cm-btn" onClick={() => setHint(true)} disabled={hint || locked} data-testid="apt-ex-hint">Show a hint</button>}
          {!locked && <button type="submit" className="cm-btn cm-btn-p" disabled={empty} data-testid="apt-ex-check">Check</button>}
          {res === 'wrong' && <button type="button" className="cm-btn" onClick={again} data-testid="apt-ex-again">Try again</button>}
        </div>
      </form>
      {hint && q.hint && !locked && <p className="cm-callout" data-testid="apt-ex-hinttext">{q.hint}</p>}
      {res === 'right' && <p className="cm-ok" role="status" data-testid="apt-ex-right">Right. The answer is {q.type === 'choice' ? q.options[q.answer] : q.answer}.</p>}
      {res === 'wrong' && <p className="cm-no" role="status" data-testid="apt-ex-wrong">Not this time. Read the worked solution below, then try again.</p>}
      {locked && (
        <section className="cm-callout apt-solution" data-testid="apt-solution">
          <b>Worked solution</b>
          <ol>{q.solution.map((l) => <li key={l}>{l}</li>)}</ol>
          {q.solutionVisual && <Suspense fallback={<Wait />}><AptVisuals list={[q.solutionVisual]} testid="apt-solution-visual" /></Suspense>}
          {q.trick && <p className="apt-trick" data-testid="apt-trick">{q.trick}</p>}
        </section>
      )}
    </div>
  );
}
