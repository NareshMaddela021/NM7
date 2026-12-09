// Placement aptitude: the pieces both the practice page and the test use: question text (with **bold** and line
// breaks), a pseudocode snippet or a technical question's SQL / code (monospace, spaces kept, as plain text), the reading passage (sticky beside the questions on a wide screen, folded on a phone), DI data, the four
// options, and the explanation shown after an answer (solution, shortcut, the common mistake, why my option is wrong).
// The timed test's countdown and question map are here too: the aptitude test and the mock company tests share them.
// A Networking and security question that a live How the web works and APIs lesson covers links it under the
// explanation (Review: <lesson>, nm7 Courses W3).
import { Link } from 'react-router-dom';
import { parseBold } from '../../../../lib/bold';
import { LETTERS, PSEUDOCODE_TOPIC, clock } from '../../../../lib/aptitude';
import { IcBook, IcCheck, IcClock, IcX } from '../../../../components/icons';
import { mcqReviewLesson } from '../../../../lib/lessons/links';
import DataView from './DataView';

export function RichText({ text, className = 'ap-text' }) {
  const paras = String(text || '').split(/\n{2,}/);
  return (
    <div className={className}>
      {paras.map((p, i) => (
        <p key={i}>
          {p.split('\n').map((line, k) => (
            <span key={k}>{k > 0 && <br />}{parseBold(line).map((x, j) => (x.b ? <strong key={j}>{x.t}</strong> : x.t))}</span>
          ))}
        </p>
      ))}
    </div>
  );
}

/** The passage of a reading question; `of` = "Questions 1 to 4 are about this passage". */
export function Passage({ passage, of }) {
  if (!passage) return null;
  return (
    <details className="ap-passage" open data-testid="ap-passage">
      <summary><strong>{passage.title || 'Passage'}</strong>{of && <span className="xs muted"> · {of}</span>}</summary>
      <RichText text={passage.text} />
    </details>
  );
}

/** A pseudocode snippet (or a technical question's SQL or code) exactly as written: monospace, spaces and line breaks
 *  kept, scrolls sideways on a phone. Rendered as text (never as HTML), so nothing in it can run. */
export function CodeBlock({ code, label = 'Pseudocode' }) {
  return (
    // tabIndex: a region that scrolls sideways must be reachable by keyboard
    <pre className="ap-code" tabIndex={0} role="region" aria-label={label} data-testid="ap-code"><code>{String(code)}</code></pre>
  );
}

/** Passage (if any), data (if any), the question text and its code block (if any). */
export function QuestionBody({ q, passage, passageNote }) {
  return (
    <div className="stack g12">
      {q.passage && <Passage passage={passage} of={passageNote} />}
      {q.data && <DataView data={q.data} />}
      <RichText text={q.text} />
      {q.code && <CodeBlock code={q.code} label={q.topic === PSEUDOCODE_TOPIC ? 'Pseudocode' : 'Code'} />}
    </div>
  );
}

/** The four options as a radio group. result: show which is right / wrong (after checking or in review). */
export function Options({ q, chosen, onChoose, locked = false, result = false, name }) {
  return (
    <div className="ap-options" role="radiogroup" aria-label="Options">
      {q.options.map((o, k) => {
        const state = result ? (k === q.answer ? 'right' : k === chosen ? 'wrong' : undefined) : undefined;
        return (
          <button
            key={o}
            type="button"
            role="radio"
            aria-checked={chosen === k}
            className="ap-option"
            data-state={state}
            disabled={locked}
            onClick={() => onChoose?.(k)}
            data-testid={`${name || 'ap'}-opt-${k}`}
          >
            <span className="ap-letter" aria-hidden="true">{LETTERS[k]}</span>
            <span className="ap-option-text">{o}</span>
            {state === 'right' && <span className="ap-mark ok"><IcCheck size={16} /><span className="sr-only">Right answer</span></span>}
            {state === 'wrong' && <span className="ap-mark bad"><IcX size={16} /><span className="sr-only">Your answer</span></span>}
          </button>
        );
      })}
    </div>
  );
}

/** After an answer: why my option is wrong, the solution, the shortcut and the common mistake. */
export function Explain({ q, chosen }) {
  const wrong = chosen !== null && chosen !== undefined && chosen !== q.answer;
  const why = wrong ? q.distractors?.[String(chosen)] : '';
  const review = q.topic === 'networking-security' ? mcqReviewLesson(q.id) : null; // lib/lessons/web/bank.js MCQ_TOPIC
  return (
    <div className="stack g12" data-testid="ap-explain">
      {why && (
        <div className="ap-why">
          <strong>Why {LETTERS[chosen]} is wrong</strong>
          <p>{why}</p>
        </div>
      )}
      <section className="stack g4">
        <strong>Solution</strong>
        <RichText text={q.solution} />
      </section>
      <section className="stack g4">
        <strong>Shortcut</strong>
        <RichText text={q.shortcut} />
      </section>
      {q.mistake && (
        <div className="pp-mistake">
          <strong>Common mistake (option {LETTERS[q.mistake.option]})</strong>
          <p>{q.mistake.text}</p>
        </div>
      )}
      {review && <Link className="small row g4 cx-review" to={review.to} data-testid="ap-review-lesson"><IcBook size={14} />Review: {review.title}</Link>}
    </div>
  );
}

/** "Similar questions": links into the same topic's practice page. */
export function Similar({ q, list }) {
  const items = (q.similar || []).map((id) => list.find((x) => x.id === id)).filter(Boolean);
  if (!items.length) return null;
  return (
    <section className="stack g4" aria-label="Similar questions">
      <strong>Similar questions</strong>
      <ul className="pp-similar">
        {items.map((s) => (
          <li key={s.id}>
            <Link to={`/me/practice/aptitude/${s.topic}?q=${s.id}`} data-testid={`ap-similar-${s.id}`}>{s.code && s.topic === PSEUDOCODE_TOPIC ? codeLine(s.code) : shortText(s.text)}</Link>
          </li>
        ))}
      </ul>
    </section>
  );
}

/** A pseudocode question's link text (they share one prompt): its first lines joined with " / ", cut at 90. */
export const codeLine = (code) => shortText(String(code || '').split('\n').slice(0, 3).map((l) => l.trim()).join(' / '));

/** The first line of a question, without bold markers, cut at 90 characters. */
export const shortText = (t) => {
  const line = String(t || '').replace(/\*\*/g, '').split('\n')[0];
  return line.length > 90 ? `${line.slice(0, 87).replace(/\s+\S*$/, '')}...` : line;
};

/** A timed test's countdown (red in the last minute). `left` is in seconds. */
export function TestTimer({ left, testid = 'ap-left' }) {
  return (
    <span className="ap-timer" data-low={left <= 60 || undefined} role="timer" aria-label={`Time left ${clock(left)}`} data-testid={testid}><IcClock size={16} />{clock(left)}</span>
  );
}

/** The question map (palette) of a timed test: one button per question. stateOf(item) gives 'answered', 'skipped' or
 *  undefined (not visited yet); a flagged item also gets data-flag. */
export function QuestionMap({ items, cur, onPick, stateOf, testid }) {
  return (
    <ol className="ap-map" data-testid={testid}>
      {items.map((x, k) => {
        const state = stateOf(x);
        return (
          <li key={k}>
            <button type="button" className="ap-map-btn" data-state={state} data-flag={x.flagged || undefined} aria-current={k === cur ? 'true' : undefined} onClick={() => onPick(k)}
              aria-label={`Question ${k + 1}${state ? `, ${state}` : ''}${x.flagged ? ', flagged' : ''}`} data-testid={testid ? `${testid}-${k}` : undefined}>{k + 1}</button>
          </li>
        );
      })}
    </ol>
  );
}
