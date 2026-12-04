// Learning paths 2.0: a roadmap step's practice questions (one at a time, options shuffled on every attempt, right or
// wrong with the reason after each answer, a final score, pass mark 70%, best score kept) and its hands-on tasks
// (tick boxes with a GitHub link). Data: lib/stepQuiz.js.
import { useState } from 'react';
import { IcCheck, IcRefresh, IcX } from '../../../components/icons';
import { LEVEL_NAME } from '../../../lib/coding';
import { newAttempt, passMark, quizFor, quizState, taskId } from '../../../lib/stepQuiz';
import '../../../styles/practice.css';

const looksLikeLink = (v) => /^(https?:\/\/)?[^\s/]+\.[^\s]+$/i.test(v.trim());

function Quiz({ questions, onFinish, onClose }) {
  const [qs] = useState(() => newAttempt(questions));
  const [i, setI] = useState(0);
  const [picked, setPicked] = useState(null);
  const [right, setRight] = useState(0);
  const [end, setEnd] = useState(null);
  const [saving, setSaving] = useState(false);
  const need = passMark(qs.length);
  if (end) {
    const passed = end.score >= need;
    return (
      <div className="lp-quiz stack g12" data-testid="lp-quiz-end" role="status">
        <strong style={{ fontSize: 20 }}>{end.score} of {qs.length} right{passed ? ': passed' : ''}</strong>
        <span className="small">{passed ? 'Well done. This step shows Passed.' : `You need ${need} of ${qs.length} to pass. Read the reasons again and try once more.`}</span>
        {end.best && <span className="small muted">Best score: {end.best.score} of {end.best.total}</span>}
        <div className="row g8" style={{ flexWrap: 'wrap' }}>
          <button type="button" className="btn btn-signal" onClick={() => onClose(true)}><IcRefresh size={16} />Try again</button>
          <button type="button" className="btn btn-outline" onClick={() => onClose(false)}>Close</button>
        </div>
      </div>
    );
  }
  const q = qs[i];
  const answered = picked !== null;
  const next = async () => {
    if (i + 1 < qs.length) { setI(i + 1); setPicked(null); return; }
    setSaving(true);
    const best = await onFinish(right, qs.length).catch(() => null);
    setSaving(false);
    setEnd({ score: right, best });
  };
  const pick = (k) => { if (answered) return; setPicked(k); if (k === q.answer) setRight((n) => n + 1); };
  return (
    <div className="lp-quiz stack g12" data-testid="lp-quiz">
      <div className="row g8" style={{ justifyContent: 'space-between', alignItems: 'center' }}>
        <span className="small muted">Question {i + 1} of {qs.length}</span>
        <span className={`px-lv px-lv-${q.level}`}>{LEVEL_NAME[q.level]}</span>
      </div>
      <strong className="lp-quiz-q">{q.q}</strong>
      {q.code && <pre className="lp-quiz-code">{q.code}</pre>}
      <div className="lp-quiz-options" role="group" aria-label="Answers">
        {q.options.map((o, k) => {
          const state = !answered ? '' : k === q.answer ? 'right' : k === picked ? 'wrong' : '';
          return (
            <button key={k} type="button" className={`lp-option ${state}`} disabled={answered && !state} aria-pressed={picked === k} onClick={() => pick(k)} data-testid={`lp-opt-${k}`}>
              {state === 'right' && <IcCheck size={16} />}{state === 'wrong' && <IcX size={16} />}<span>{o}</span>
            </button>
          );
        })}
      </div>
      {answered && (
        <p className={`lp-why ${picked === q.answer ? 'right' : 'wrong'}`} role="status" data-testid="lp-why">
          <strong>{picked === q.answer ? 'Right. ' : 'Not quite. '}</strong>{q.why}
        </p>
      )}
      <div className="row g8">
        <button type="button" className="btn btn-signal" disabled={!answered || saving} onClick={next} data-testid="lp-quiz-next">{i + 1 < qs.length ? 'Next' : 'See my score'}</button>
        <button type="button" className="btn btn-ghost" onClick={() => onClose(false)}>Stop</button>
      </div>
    </div>
  );
}

function Task({ id, text, value, onSave }) {
  const [gh, setGh] = useState(value?.github || '');
  const bad = gh.trim() && !looksLikeLink(gh);
  return (
    <li className="lp-task" data-testid={`lp-task-${id}`}>
      <label className="lp-topic" data-on={value?.done || undefined}>
        <input type="checkbox" checked={!!value?.done} onChange={(e) => onSave({ done: e.target.checked, github: value?.github || '' })} />
        <span>{text}</span>
      </label>
      <div className="row g8 lp-task-link">
        <input className="input" value={gh} onChange={(e) => setGh(e.target.value)} onBlur={() => { if (!bad && gh.trim() !== (value?.github || '')) onSave({ done: !!value?.done, github: gh.trim() }); }}
          placeholder="Submit a GitHub link" aria-label={`GitHub link for: ${text}`} aria-invalid={bad || undefined} inputMode="url" />
      </div>
      {bad && <span className="xs error">Add a full link, for example https://github.com/you/project</span>}
    </li>
  );
}

export default function StepPractice({ slug, step, prog, save, recordQuiz }) {
  const data = quizFor(slug, step.id);
  const [open, setOpen] = useState(0); // 0 closed; a number starts a fresh attempt each time
  if (!data) return null;
  const { best, passed } = quizState(prog, step.id);
  const n = data.questions.length;
  return (
    <div className="stack g12">
      {n > 0 && (
        <div className="lp-practice" data-testid={`lp-practice-${step.id}`}>
          <strong className="row g8" style={{ alignItems: 'center' }}>Practice questions for this step{passed && <span className="lp-tag lp-tag-pass"><IcCheck size={12} />Passed</span>}</strong>
          <span className="small muted">{n} questions · about {n} min · pass mark {passMark(n)} of {n} · Best score: {best ? `${best.score} of ${best.total}` : 'none yet'}</span>
          {open
            ? <Quiz key={open} questions={data.questions} onFinish={(score, total) => recordQuiz(step.id, score, total)} onClose={(again) => setOpen(again ? open + 1 : 0)} />
            : <button type="button" className="btn btn-signal" style={{ alignSelf: 'flex-start' }} onClick={() => setOpen(1)} data-testid={`lp-quiz-start-${step.id}`}>{best ? 'Try again' : 'Start practice'}</button>}
        </div>
      )}
      {data.tasks.length > 0 && (
        <div className="stack g8">
          <strong className="small">Hands-on tasks</strong>
          <ul className="lp-tasks">
            {data.tasks.map((t, i) => {
              const id = taskId(step.id, i);
              return <Task key={id} id={id} text={t} value={prog.tasks?.[id]} onSave={(v) => save({ tasks: { ...(prog.tasks || {}), [id]: v } })} />;
            })}
          </ul>
        </div>
      )}
    </div>
  );
}
