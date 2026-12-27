// Excel course (slug excel), one practice task or the assignment that is not a formula: what Excel does through its
// menus (Power Query, a pivot, a chart, Goal Seek, a macro, a shortcut), where nm7's sheet has nothing to judge. Two
// kinds (lib/excelcourse/answer.js): "choice", pick the one right option of 3 or 4, and "order", put the steps in order
// (shown mixed up, moved with Up and Down). The task may show its data on nm7's sheet, read only (sheet). Check marks
// it here and sends the answer to the server, which marks it again (app/lessons/excelcourse.py); then the worked
// solution shows, step by step, right or wrong. A wrong answer can be tried again; Practice tasks complete once all 10
// are right, as with the formula tasks.
import { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { makeSheet } from '../../../../../lib/excel/sheet';
import { snap } from '../../../../../lib/excel/recorder';
import { answerText, isRight, startOrder } from '../../../../../lib/excelcourse/answer';
import { useCourseT } from '../../../../../lib/lessons/strings';
import { SheetGrid } from '../../ExcelGrid';
import '../../../../../styles/excel.css';

function Order({ q, pick, setPick, locked }) {
  const move = (k, d) => setPick((p) => { const n = [...p]; [n[k], n[k + d]] = [n[k + d], n[k]]; return n; });
  return (
    <ol className="py-order" data-testid="xl-ex-order" aria-label="The steps, in the order you put them">
      {pick.map((x, k) => (
        <li key={x} className="py-card" data-testid={`xl-ex-step-${k}`}>
          <span className="py-card-n" aria-hidden="true">{k + 1}</span>
          <span className="py-order-t">{q.steps[x]}</span>
          <span className="py-order-btns">
            <button type="button" className="cm-ibtn" disabled={locked || k === 0} onClick={() => move(k, -1)} aria-label={`Move up: ${q.steps[x]}`} data-testid={`xl-ex-up-${k}`}>Up</button>
            <button type="button" className="cm-ibtn" disabled={locked || k === pick.length - 1} onClick={() => move(k, 1)} aria-label={`Move down: ${q.steps[x]}`} data-testid={`xl-ex-down-${k}`}>Down</button>
          </span>
        </li>
      ))}
    </ol>
  );
}

/** The task's data on nm7's sheet, read only. */
function Data({ q }) {
  const t = useCourseT();
  const picture = useMemo(() => snap({ sheet: makeSheet(q.sheet), ov: { arrows: [] } }), [q]);
  return (
    <figure className="xl-ex-data" data-testid="xl-ex-data">
      <figcaption className="cm-mut cm-small">The data</figcaption>
      <div className="xl-ws-grid"><SheetGrid snap={picture} t={t} testid="xl-ex-grid" label={`${q.title}: the data`} /></div>
    </figure>
  );
}

export default function XlExercise({ q, back, prev, next, solved = false, onResult }) {
  const first = useMemo(() => (q.type === 'order' ? startOrder(q) : null), [q]);
  const [pick, setPick] = useState(first);
  const [res, setRes] = useState(null); // null | 'right' | 'wrong'
  const [hint, setHint] = useState(false);
  const locked = res !== null;
  const check = async (e) => {
    e?.preventDefault();
    if (pick === null) return;
    const ok = isRight(q, pick);
    setRes(ok ? 'right' : 'wrong');
    await onResult?.({ lang: 'excel', passed: ok, passedTests: ok ? 1 : 0, totalTests: 1, answer: answerText(q, pick) });
  };
  const again = () => { setRes(null); setPick(first); };
  const right = q.type === 'choice' ? q.options[q.answer] : null;
  return (
    <div className="cm-card cm-read" data-testid="xl-exercise">
      <nav className="py-ex-nav">
        {back && <Link to={back.path} className="cm-textbtn" data-testid="xl-ex-back">{back.title}</Link>}
        <span className="py-ex-pn">
          {prev && <Link to={prev.path} className="cm-btn" data-testid="xl-ex-prev">Previous</Link>}
          {next && <Link to={next.path} className="cm-btn" data-testid="xl-ex-next">Next</Link>}
        </span>
      </nav>
      <p className="cm-mut cm-small">{q.display} · {q.level}{solved || res === 'right' ? ' · Solved' : ''}</p>
      <h1 data-testid="xl-ex-title">{q.title}</h1>
      <p className="cm-task" data-testid="xl-ex-prompt">{q.prompt}</p>
      {q.sheet && <Data q={q} />}
      <form onSubmit={check}>
        {q.type === 'choice' ? (
          <fieldset className="py-options" data-testid="xl-ex-options">
            <legend className="cm-mut cm-small">Pick one answer</legend>
            {q.options.map((o, k) => (
              <label key={o} className="cm-mcq-opt" data-state={locked ? (k === q.answer && res === 'right' ? 'right' : pick === k && res === 'wrong' ? 'wrong' : undefined) : undefined}>
                <input type="radio" name={`xl-${q.id}`} checked={pick === k} disabled={locked} onChange={() => setPick(k)} data-testid={`xl-ex-opt-${k}`} />
                <span>{o}</span>
              </label>
            ))}
          </fieldset>
        ) : (
          <>
            <p className="cm-mut cm-small">Put the steps in the order you do them in Excel. Move a step with Up and Down.</p>
            <Order q={q} pick={pick} setPick={setPick} locked={locked} />
          </>
        )}
        <div className="cm-mcq-actions">
          {q.hint && <button type="button" className="cm-btn" onClick={() => setHint(true)} disabled={hint || locked} data-testid="xl-ex-hint">Show a hint</button>}
          {!locked && <button type="submit" className="cm-btn cm-btn-p" disabled={pick === null} data-testid="xl-ex-check">Check</button>}
          {res === 'wrong' && <button type="button" className="cm-btn" onClick={again} data-testid="xl-ex-again">Try again</button>}
        </div>
      </form>
      {hint && q.hint && !locked && <p className="cm-callout" data-testid="xl-ex-hinttext">{q.hint}</p>}
      {res === 'right' && <p className="cm-ok" role="status" data-testid="xl-ex-right">Right.{right ? ` The answer is: ${right}` : ' Every step is in its place.'}</p>}
      {res === 'wrong' && <p className="cm-no" role="status" data-testid="xl-ex-wrong">Not this time. Read the worked solution below, then try again.</p>}
      {locked && (
        <section className="cm-callout" data-testid="xl-ex-solution">
          <b>Worked solution</b>
          {q.type === 'order' && res === 'wrong' && (
            <>
              <p className="cm-small">The right order:</p>
              <ol data-testid="xl-ex-right-order">{q.steps.map((s) => <li key={s}>{s}</li>)}</ol>
              <p className="cm-small">Why:</p>
            </>
          )}
          <ol>{q.solution.map((l) => <li key={l}>{l}</li>)}</ol>
        </section>
      )}
    </div>
  );
}
