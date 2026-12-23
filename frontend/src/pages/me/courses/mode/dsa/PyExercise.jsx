// Python course (PLAN PY), Chapter 0 (Before you code, no Python yet): a picture exercise, in place of a coding
// problem (lessons 0.3 to 0.6; lesson 0.7's typing tasks are small programs in the coding workspace). Three kinds:
//   order    put the steps in order: { steps: [the steps in the right order] }; shown mixed up (the same way every
//            time), moved with Up and Down
//   missing  find the missing step: { steps: [...], gap: index of the missing one, options, answer }
//   flow     finish the flowchart: { flow: { nodes, edges }, blank: the node id to fill, options, answer }
// Check marks it here (nothing to run, no code); a right answer is reported like a solved problem (onResult), so the
// lesson's Exercises complete once all are right. hint and explain: a nudge before, the reason after.
import { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { CardsView, FlowView } from '../../PyViews';

export const EXERCISE_TYPES = ['order', 'missing', 'flow'];
export const isExercise = (q) => EXERCISE_TYPES.includes(q?.type);

/** The steps mixed up, the same way every time for this exercise (never already in order). */
export function mixed(id, steps) {
  let seed = [...String(id)].reduce((n, c) => (n * 31 + c.charCodeAt(0)) >>> 0, 7);
  const rnd = () => { seed = (seed * 1103515245 + 12345) >>> 0; return seed / 2 ** 32; };
  const idx = steps.map((_, k) => k);
  for (let k = idx.length - 1; k > 0; k -= 1) { const j = Math.floor(rnd() * (k + 1)); [idx[k], idx[j]] = [idx[j], idx[k]]; }
  if (idx.every((x, k) => x === k)) idx.push(idx.shift());
  return idx;
}

/** Is this answer right? order: the order picked (indexes into steps); missing and flow: the option picked. */
export const exerciseRight = (q, pick) => (q.type === 'order' ? Array.isArray(pick) && pick.every((x, k) => x === k) && pick.length === q.steps.length : pick === q.answer);

function Order({ q, pick, setPick, locked }) {
  const move = (k, d) => setPick((p) => { const n = [...p]; [n[k], n[k + d]] = [n[k + d], n[k]]; return n; });
  return (
    <ol className="py-order" data-testid="py-order">
      {pick.map((x, k) => (
        <li key={x} className="py-card" data-testid={`py-order-${k}`}>
          <span className="py-card-n" aria-hidden="true">{k + 1}</span>
          <span className="py-order-t">{q.steps[x]}</span>
          <span className="py-order-btns">
            <button type="button" className="cm-ibtn" disabled={locked || k === 0} onClick={() => move(k, -1)} aria-label={`Move up: ${q.steps[x]}`} data-testid={`py-up-${k}`}>Up</button>
            <button type="button" className="cm-ibtn" disabled={locked || k === pick.length - 1} onClick={() => move(k, 1)} aria-label={`Move down: ${q.steps[x]}`} data-testid={`py-down-${k}`}>Down</button>
          </span>
        </li>
      ))}
    </ol>
  );
}

function Choose({ q, pick, setPick, locked }) {
  return (
    <fieldset className="py-options" data-testid="py-options">
      <legend className="cm-mut cm-small">{q.type === 'flow' ? 'What goes in the box with ?' : 'Which step is missing?'}</legend>
      {q.options.map((o, k) => (
        <label key={o} className="cm-mcq-opt">
          <input type="radio" name={`ex-${q.id}`} checked={pick === k} disabled={locked} onChange={() => setPick(k)} data-testid={`py-opt-${k}`} />
          <span>{o}</span>
        </label>
      ))}
    </fieldset>
  );
}

/** lang: the course's language, sent with the result (the server takes a result only in a language its course runs). */
export default function PyExercise({ q, lang = 'python', back, prev, next, solved = false, onResult }) {
  const start = useMemo(() => (q.type === 'order' ? mixed(q.id, q.steps) : null), [q]);
  const [pick, setPick] = useState(start);
  const [res, setRes] = useState(null); // null | 'right' | 'wrong'
  const [hint, setHint] = useState(false);
  const check = async () => {
    const ok = exerciseRight(q, pick);
    setRes(ok ? 'right' : 'wrong');
    await onResult?.({ lang, passed: ok, passedTests: ok ? 1 : 0, totalTests: 1 });
  };
  const flow = q.type === 'flow' ? { kind: 'flow', name: 'Flowchart', ...q.flow, nodes: q.flow.nodes.map((n) => (n.id === q.blank ? { ...n, text: res === 'right' ? q.options[q.answer] : null } : n)) } : null;
  return (
    <div className="cm-card cm-read" data-testid="py-exercise">
      <nav className="py-ex-nav">
        {back && <Link to={back.path} className="cm-textbtn" data-testid="py-ex-back">{back.title}</Link>}
        <span className="py-ex-pn">
          {prev && <Link to={prev.path} className="cm-btn" data-testid="py-ex-prev">Previous</Link>}
          {next && <Link to={next.path} className="cm-btn" data-testid="py-ex-next">Next</Link>}
        </span>
      </nav>
      <p className="cm-mut cm-small">{q.display} · {q.level}{solved || res === 'right' ? ' · Solved' : ''}</p>
      <h1>{q.title}</h1>
      <p className="cm-task">{q.prompt}</p>
      {q.type === 'order' && <Order q={q} pick={pick} setPick={setPick} locked={res === 'right'} />}
      {q.type === 'missing' && (
        <>
          <CardsView v={{ kind: 'cards', items: q.steps, missing: res === 'right' ? undefined : q.gap }} />
          <Choose q={q} pick={pick} setPick={(k) => { setPick(k); setRes(null); }} locked={res === 'right'} />
        </>
      )}
      {q.type === 'flow' && (
        <>
          <FlowView v={flow} />
          <Choose q={q} pick={pick} setPick={(k) => { setPick(k); setRes(null); }} locked={res === 'right'} />
        </>
      )}
      <div className="cm-mcq-actions">
        {q.hint && <button type="button" className="cm-btn" onClick={() => setHint(true)} disabled={hint} data-testid="py-ex-hint">Show a hint</button>}
        <button type="button" className="cm-btn cm-btn-p" onClick={check} disabled={pick == null || res === 'right'} data-testid="py-ex-check">Check</button>
      </div>
      {hint && q.hint && <p className="cm-callout" data-testid="py-ex-hinttext">{q.hint}</p>}
      {res === 'right' && <p className="cm-ok" role="status" data-testid="py-ex-right">Right. {q.explain}</p>}
      {res === 'wrong' && <p className="cm-no" role="status" data-testid="py-ex-wrong">Not yet. {q.type === 'order' ? 'Some steps are in the wrong place.' : 'That is not the one.'} Try again{q.hint && !hint ? ', or open the hint' : ''}.</p>}
    </div>
  );
}
