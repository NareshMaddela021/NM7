// The parts of the coding layout's left tabs (CodingLayout.jsx), kept light (no editor) so other pages can show them:
// an example (Input / Output / Explanation), the hints opened one at a time, the Tutorial (the idea step by step, then
// the full solution with time and memory) and My submissions.
import { useEffect, useState } from 'react';
import { IcCheck, IcChevronDown } from '../../../../components/icons';
import '../../../../styles/codingLayout.css';

/** Hints, opened one at a time: Hint 1 first, then the next once the one before is open. */
export function HintSteps({ hints, names }) {
  const [shown, setShown] = useState(0);
  if (!hints?.length) return <p className="muted" data-testid="cl-hints">No hints for this question yet.</p>;
  return (
    <div className="stack g8" data-testid="cl-hints">
      {hints.slice(0, shown).map((h, k) => (
        <div key={k} className="cl-hint" data-testid={`cl-hint-${k + 1}`}><b>{names?.[k] || `Hint ${k + 1}`}</b><p>{h}</p></div>
      ))}
      {shown < hints.length && (
        <button type="button" className="btn btn-outline btn-sm cl-self" onClick={() => setShown(shown + 1)} data-testid="cl-hint-next">
          <IcChevronDown size={14} />{shown === 0 ? `Show hint 1 of ${hints.length}` : `Show hint ${shown + 1} of ${hints.length}`}
        </button>
      )}
    </div>
  );
}

/** One example: Input, Output and (when there is one) Explanation. */
export function ExampleBlock({ n, input, output, explanation, inputNode, outputNode }) {
  return (
    <div className="cl-example" data-testid={`cl-example-${n}`}>
      <b className="small">Example {n}</b>
      <div className="cl-io"><span className="cl-io-h">Input</span>{inputNode || <pre className="cl-pre">{input || '(no input)'}</pre>}</div>
      <div className="cl-io"><span className="cl-io-h">Output</span>{outputNode || <pre className="cl-pre">{output}</pre>}</div>
      {explanation && <div className="cl-io"><span className="cl-io-h">Explanation</span><p>{explanation}</p></div>}
    </div>
  );
}

/** The Tutorial tab: the idea step by step, then the full solution (time and memory) at the end. lock: until solved,
 *  the solution waits behind "Show the full solution" (a confirm). */
export function Tutorial({ steps = [], why = '', solution = null, time = '', memory = '', mistake = '', locked = false, onShow }) {
  const [show, setShow] = useState(!locked);
  const [ask, setAsk] = useState(false);
  useEffect(() => { if (!locked) setShow(true); }, [locked]);
  return (
    <div className="stack g16" data-testid="cl-tutorial">
      <div className="stack g8">
        <strong className="small">The idea, step by step</strong>
        {steps.length ? <ol className="cl-steps" data-testid="cl-tut-steps">{steps.map((s, k) => <li key={k}>{s}</li>)}</ol> : <p className="muted">The steps for this question are coming soon. The hints point the way.</p>}
        {why && <p data-testid="cl-tut-why"><b>Why it works: </b>{why}</p>}
      </div>
      <div className="stack g8" data-testid="cl-tut-solution">
        <strong className="small">The full solution</strong>
        {show ? (
          <>
            {solution}
            {(time || memory) && (
              <dl className="cl-cost" data-testid="cl-tut-cost">
                {time && <div><dt className="small muted">Time</dt><dd><code>{time}</code></dd></div>}
                {memory && <div><dt className="small muted">Memory</dt><dd><code>{memory}</code></dd></div>}
              </dl>
            )}
            {mistake && <div className="cl-mistake"><strong className="small">A common mistake</strong><p>{mistake}</p></div>}
          </>
        ) : ask ? (
          <div className="cl-confirm" role="group" aria-label="Show the solution?">
            <p>Are you sure? You can still solve it after, but trying first is how the practice sticks.</p>
            <div className="row g8 wrap">
              <button type="button" className="btn btn-ink btn-sm" onClick={() => { setShow(true); onShow?.(); }} data-testid="cl-solution-yes">Yes, show it</button>
              <button type="button" className="btn btn-outline btn-sm" onClick={() => setAsk(false)}>Cancel</button>
            </div>
          </div>
        ) : (
          <button type="button" className="btn btn-outline btn-sm cl-self" onClick={() => setAsk(true)} data-testid="cl-solution-show">Show the full solution</button>
        )}
      </div>
    </div>
  );
}

const VERDICT = { accepted: 'Accepted', wrong: 'Wrong answer', error: 'Error' };
const when = (ms) => { try { return ms ? new Date(ms).toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }) : ''; } catch { return ''; } };

/** My submissions: newest first, each with its result and time. rows: [{ verdict, lang, detail, at }] */
export function SubmissionList({ rows, empty = 'No submissions yet. Press Submit to check your code against every test.' }) {
  if (!rows?.length) return <p className="muted" data-testid="cl-subs">{empty}</p>;
  return (
    <ul className="cl-subs" data-testid="cl-subs">
      {rows.map((s, k) => (
        <li key={k} className="cl-sub" data-testid={`cl-sub-${k + 1}`}>
          <span className={`cl-verdict ${s.verdict === 'accepted' ? 'ok' : 'bad'}`}>{s.verdict === 'accepted' && <IcCheck size={14} />}{VERDICT[s.verdict] || s.verdict}</span>
          {s.lang && <span>{s.lang}</span>}
          {s.detail && <span>{s.detail}</span>}
          <span className="muted small">{when(s.at)}</span>
        </li>
      ))}
    </ul>
  );
}

