// Programming basics on the practice problem page: the description (type, the Learn box or "Review the lesson", the
// task with its code blocks, the sample input and output), and the solution, which opens after 2 wrong submits and
// gives no points when it is opened before the problem is solved. Same panels and engine as Coding practice.
import { useEffect, useRef, useState } from 'react';
import { IcBook, IcCheck, IcLock, IcPlay } from '../../../../components/icons';
import { CHECKPOINT_POINTS, POINTS, TRIES_FOR_SOLUTION, TYPE_NAME, basicsTopicById, learnOf, solutionOpen, textParts, wrongTries } from '../../../../lib/basics';
import { runStdio } from '../../../../lib/coding/run';
import { Level } from '../PracticeHome';
import { ExampleBlock } from './CodingParts';

/** A problem's text: paragraphs with `inline code`, and ```code blocks```. */
export function RichText({ text }) {
  return (
    <div className="stack g8 pb-text">
      {textParts(text).map((b, k) => (b.code !== undefined
        ? <pre key={k} className="px-pre px-code">{b.code}</pre>
        : <p key={k} className="px-text">{b.para.map((x, j) => (x.code !== undefined ? <code key={j}>{x.code}</code> : <span key={j}>{x.text}</span>))}</p>))}
    </div>
  );
}

/** The Learn box: 3 to 6 short lines and an example the student can run right here. */
export function LearnBox({ topic, lang = 'python', open = true }) {
  const learn = learnOf(topic, lang);
  const [out, setOut] = useState(null);
  const job = useRef(null);
  useEffect(() => () => job.current?.stop(), []);
  if (!learn) return null;
  const run = async () => {
    job.current?.stop();
    setOut({ status: 'running' });
    const r = runStdio({ lang: learn.lang, code: learn.example, p: { kind: 'stdio' }, cases: [{ args: [topic.learn?.input || ''], expected: null }] });
    job.current = r;
    const res = await r.done;
    if (job.current === r) setOut(res);
  };
  const body = (
    <div className="stack g8">
      <ul className="pb-learn-lines">{learn.lines.map((l, k) => <li key={k}>{l}</li>)}</ul>
      {learn.example && (
        <div className="stack g4">
          <span className="small muted">Example</span>
          <pre className="px-pre px-code" data-testid="pb-example">{learn.example}</pre>
          <span className="row g8 wrap">
            <button type="button" className="btn btn-outline pp-self" onClick={run} disabled={out?.status === 'running'} data-testid="pb-run-example"><IcPlay size={16} />Run the example</button>
          </span>
          {out && <ExampleOut res={out} lang={learn.lang} />}
        </div>
      )}
    </div>
  );
  if (open) {
    return (
      <section className="pb-learn" aria-label="Learn" data-testid="pb-learn">
        <strong className="row g8"><IcBook size={16} />Learn: {topic.name}</strong>
        {body}
      </section>
    );
  }
  return (
    <details className="pb-learn" data-testid="pb-review">
      <summary><strong className="row g8"><IcBook size={16} />Review the lesson</strong></summary>
      {body}
    </details>
  );
}

function ExampleOut({ res, lang }) {
  if (res.status === 'running') return <p className="px-note" role="status">{lang === 'python' ? 'Running... (Python loads the first time)' : 'Running...'}</p>;
  if (res.status === 'ok') {
    const c = res.cases[0] || {};
    return <div className="stack g4"><span className="small muted">Output</span><pre className={`px-pre ${c.error ? 'pp-wrong' : ''}`} data-testid="pb-example-out">{c.error || c.got || '(nothing printed)'}</pre></div>;
  }
  return <p className="px-note bad" role="alert">{res.error || 'The example did not run. Try again.'}</p>;
}

/** How a program reads its input, per language (the sample-input line under the description). */
export const READS_WITH = { python: 'input()', c: 'scanf / fgets', cpp: 'cin', java: 'your Scanner', javascript: 'readFileSync(0)' };

/** The left panel's Description for a basics problem. */
export function BasicsDescription({ p, solved, lang }) {
  const t = basicsTopicById(p.topic);
  const first = p.tests?.[0];
  return (
    <div className="stack g16" data-testid="pp-desc">
      <h1 className="pp-title">{p.n}. {p.title}</h1>
      <div className="row g8 wrap">
        <Level level={p.level} />
        <span className="px-tag" data-testid="pb-type">{TYPE_NAME[p.type] || p.type}</span>
        {t && <span className="px-tag">{t.name}</span>}
        {solved && <span className="px-solved" data-testid="px-solved"><IcCheck size={14} />Solved</span>}
      </div>
      {t && <LearnBox key={`${t.id}-${p.first}`} topic={t} lang={lang} open={p.first} />}
      <RichText text={p.text} />
      {p.type === 'fix' && <p className="small muted">The broken code is already in the editor. Fix it, then press Run.</p>}
      {p.type === 'change' && <p className="small muted">The code to change is already in the editor.</p>}
      {p.files && Object.entries(p.files).map(([name, text]) => (
        <div key={name} className="stack g4"><strong className="small">File {name}</strong><pre className="px-pre">{text}</pre></div>
      ))}
      {(p.tests || []).slice(0, 3).map((t, k) => (
        <ExampleBlock key={k} n={k + 1}
          inputNode={<pre className="cl-pre" data-testid={k === 0 && t.in !== '' ? 'pb-sample-in' : undefined}>{t.in === '' ? '(no input)' : t.in}</pre>}
          outputNode={<pre className="cl-pre" data-testid={k === 0 ? 'pb-sample-out' : undefined}>{t.out}</pre>} />
      ))}
      {first && first.in !== '' && <span className="xs muted" data-testid="pb-reads">The sample input is already in the Testcase panel: Run feeds it to {READS_WITH[lang] || 'your program'} for you.</span>}
      <p className="xs muted">The output must match exactly, capital letters too. Spaces at the end of a line and one last empty line do not matter. {POINTS} points for your first solve.</p>
    </div>
  );
}

/** The Solution tab: locked until the problem is solved or after 2 wrong submits; opening it before solving gives
 *  no points for this problem (the server is told, onSaw). */
export function BasicsSolution({ saved, onSaw, children }) {
  const [ask, setAsk] = useState(false);
  const solved = !!saved?.solved;
  const tries = wrongTries(saved?.submissions);
  const seen = !!saved?.sawSolution;
  if (solved || seen) return children;
  if (!solutionOpen({ solved, submissions: saved?.submissions })) {
    const left = TRIES_FOR_SOLUTION - tries;
    return (
      <div className="stack g12" data-testid="pp-solution-locked">
        <p className="row g8"><IcLock size={18} /><strong>Try it first.</strong></p>
        <p className="muted small" data-testid="pb-tries-left">The solution opens after {TRIES_FOR_SOLUTION} wrong tries with Submit. {left === TRIES_FOR_SOLUTION ? `You have not submitted yet.` : `${left} more to go.`} The hints can help.</p>
      </div>
    );
  }
  return (
    <div className="stack g12" data-testid="pp-solution-locked">
      <p className="row g8"><IcLock size={18} /><strong>The solution is ready.</strong></p>
      <p className="muted small">If you open it before you solve the problem, this problem gives no points (you can still solve it).</p>
      {ask ? (
        <div className="pp-confirm" role="group" aria-label="Show the solution?">
          <p>Show the solution? This problem will give 0 points.</p>
          <div className="row g8 wrap">
            <button type="button" className="btn btn-ink" onClick={() => { setAsk(false); onSaw(); }} data-testid="pp-solution-yes">Yes, show it</button>
            <button type="button" className="btn btn-outline" onClick={() => setAsk(false)}>Cancel</button>
          </div>
        </div>
      ) : <button type="button" className="btn btn-outline pp-self" onClick={() => setAsk(true)} data-testid="pp-solution-anyway">Show solution</button>}
    </div>
  );
}

export const CHECKPOINT_NOTE = `5 questions: predict the output and spot the bug. Get 4 right for +${CHECKPOINT_POINTS} points and the topic badge.`;
