// Learning paths 2.0: a roadmap step's practice questions (one at a time, options shuffled on every attempt, right or
// wrong with the reason after each answer, a final score, pass mark 70%, best score kept) and its hands-on tasks
// (each with the proof it asks for: a GitHub link, any https link, a file or a written answer; "Mark as done" only
// once there is proof; done tasks can show on the Job Profile). Data: lib/stepQuiz.js and lib/taskProof.js.
import { useState } from 'react';
import { IcAlert, IcCheck, IcRefresh, IcSwap, IcUndo, IcUpload, IcX } from '../../../components/icons';
import ProofShown from '../../../components/ProofShown';
import { FirstSolveShare } from '../../../components/PracticeShare';
import { LEVEL_NAME } from '../../../lib/coding';
import { newAttempt, passMark, quizFor, quizState, taskId } from '../../../lib/stepQuiz';
import { MAX_TEXT, MAX_URL, MIN_WORDS, PROOFS, PROOF_LABEL, STATUS_LABEL, fileError, fileSize, normTask, normValue, proofError, stepTaskProgress, taskStatus, wordCount } from '../../../lib/taskProof';
import '../../../styles/practice.css';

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

/** The proof input for one kind: a GitHub link, any https link, a written answer or a file. */
function ProofInput({ id, kind, initial, busy, onSave, onCancel }) {
  const [val, setVal] = useState(initial || '');
  const [file, setFile] = useState(null);
  const [touched, setTouched] = useState(false);
  const err = kind === 'file' ? (file ? fileError(file) : '') : proofError(kind, val);
  const ready = kind === 'file' ? !!file && !err : !err;
  const submit = (e) => { e.preventDefault(); setTouched(true); if (ready && !busy) onSave(kind === 'file' ? { kind: 'file', file } : { kind: 'proof', type: kind, value: val.trim() }); };
  const label = { github: 'GitHub repo link', link: 'Link to your work', text: 'Your answer', file: 'Photo or PDF of your work' }[kind];
  const errId = `${id}-proof-err`;
  const showErr = (touched || (kind === 'file' && file)) && err;
  return (
    <form className="stack g8 lp-proof-form" onSubmit={submit} noValidate>
      <label className="small" htmlFor={`${id}-proof`}>{label}</label>
      {kind === 'text' ? (
        <>
          <textarea id={`${id}-proof`} className="input lp-proof-text" rows={5} value={val} maxLength={MAX_TEXT} onChange={(e) => setVal(e.target.value)} onBlur={() => setTouched(true)}
            placeholder={`Write at least ${MIN_WORDS} words in your own words`} aria-invalid={showErr ? true : undefined} aria-describedby={showErr ? errId : `${id}-words`} data-testid={`${id}-input`} />
          <span className="xs muted" id={`${id}-words`} aria-live="polite">{wordCount(val)} of {MIN_WORDS} words</span>
        </>
      ) : kind === 'file' ? (
        <>
          <input id={`${id}-proof`} type="file" className="input" accept=".jpg,.jpeg,.png,.pdf,image/jpeg,image/png,application/pdf" onChange={(e) => { setFile(e.target.files?.[0] || null); setTouched(true); }}
            aria-invalid={showErr ? true : undefined} aria-describedby={showErr ? errId : `${id}-file-hint`} data-testid={`${id}-input`} />
          <span className="xs muted" id={`${id}-file-hint`}>{file && !err ? `${file.name} (${fileSize(file.size)})` : 'JPG, PNG or PDF, up to 5 MB'}</span>
        </>
      ) : (
        <input id={`${id}-proof`} className="input" type="url" inputMode="url" value={val} maxLength={MAX_URL} onChange={(e) => setVal(e.target.value)} onBlur={() => setTouched(true)}
          placeholder={kind === 'github' ? 'https://github.com/you/project' : 'https://...'} aria-invalid={showErr ? true : undefined} aria-describedby={showErr ? errId : undefined} data-testid={`${id}-input`} />
      )}
      {showErr && <span className="xs error" id={errId} role="alert">{err}</span>}
      <div className="row g8 lp-task-actions">
        <button type="submit" className="btn btn-outline" disabled={busy || (kind === 'file' && !file)} data-testid={`${id}-save`}><IcUpload size={16} />{busy ? 'Saving...' : 'Save proof'}</button>
        {onCancel && <button type="button" className="btn btn-ghost" onClick={onCancel}>Cancel</button>}
      </div>
    </form>
  );
}

function Task({ id, task, value, onAction, slug }) {
  const v = normValue(value, task.proof);
  const status = taskStatus(value);
  const [editing, setEditing] = useState(false);
  // The suggested kind is chosen at first; the person can use another kind (a saved proof keeps the kind it was saved as).
  const [kind, setKind] = useState(v.proof?.type || task.proof);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [share, setShare] = useState(null); // the server's share block after "Mark as done" (first time only)
  const run = async (action) => {
    setBusy(true); setError('');
    try {
      const r = await onAction(action);
      if (action.kind === 'proof' || action.kind === 'file') setEditing(false);
      setShare(action.kind === 'done' && action.on ? r?.share || null : null);
    } catch (e) { setError(e.message || 'Could not save. Please try again.'); } finally { setBusy(false); }
  };
  const showInput = !v.proof || editing;
  return (
    <li className="lp-task" data-testid={`lp-task-${id}`} data-status={status}>
      <div className="lp-task-head">
        <span className="lp-task-text">{task.text}</span>
        <span className={`lp-tag lp-st lp-st-${status}`} data-testid={`${id}-status`}>{status === 'done' && <IcCheck size={12} />}{STATUS_LABEL[status]}</span>
      </div>
      <span className="xs muted" data-testid={`${id}-suggested`}>Suggested proof: {PROOF_LABEL[task.proof]}</span>
      {v.needsProof && (
        <p className="xs lp-proof-remind" role="note" data-testid={`${id}-remind`}><IcAlert size={14} />Add proof for this task. It stays done, but it can only show on your Job Profile once it has proof.</p>
      )}
      {v.proof && !editing && (
        <div className="stack g4 lp-proof-saved">
          <span className="xs muted" data-testid={`${id}-kind`}>Your proof: {PROOF_LABEL[v.proof.type]}</span>
          <ProofShown proof={v.proof} filePath={(fid) => `/api/me/roadmap-proofs/file/${fid}`} />
          <button type="button" className="btn btn-ghost btn-sm" style={{ alignSelf: 'flex-start' }} onClick={() => setEditing(true)} disabled={busy} data-testid={`${id}-replace`}><IcSwap size={14} />Replace proof</button>
        </div>
      )}
      {showInput && (
        <>
          <div className="lp-proof-kind">
            <label className="small" htmlFor={`${id}-kind-select`}>Use another kind of proof</label>
            <select id={`${id}-kind-select`} className="input" value={kind} disabled={busy} onChange={(e) => setKind(e.target.value)} data-testid={`${id}-kind-select`}>
              {PROOFS.map((p) => <option key={p} value={p}>{PROOF_LABEL[p]}{p === task.proof ? ' (suggested)' : ''}</option>)}
            </select>
          </div>
          <ProofInput key={editing ? 'edit' : 'new'} id={id} kind={kind} initial={v.github || ''} busy={busy} onSave={run} onCancel={editing ? () => setEditing(false) : null} />
        </>
      )}
      <div className="row g8 lp-task-actions">
        {v.done
          ? <button type="button" className="btn btn-outline" disabled={busy} onClick={() => run({ kind: 'done', on: false })} data-testid={`${id}-undo`}><IcUndo size={16} />Undo done</button>
          : <button type="button" className="btn btn-signal" disabled={busy || !v.proof} onClick={() => run({ kind: 'done', on: true })} data-testid={`${id}-done`}><IcCheck size={16} />Mark as done</button>}
        {!v.done && !v.proof && <span className="xs muted">Save your proof first to mark this task as done.</span>}
      </div>
      {v.done && v.proof && (
        <label className="lp-topic lp-show">
          <input type="checkbox" checked={v.show} disabled={busy} onChange={(e) => run({ kind: 'show', on: e.target.checked })} data-testid={`${id}-show`} />
          <span>Show on my Job Profile</span>
        </label>
      )}
      {v.done && slug && <FirstSolveShare share={share} what={{ kind: 'proof', item: `${slug}:${id}` }} label="Share this" testid={`${id}-share`} />}
      {error && <span className="xs error" role="alert">{error}</span>}
    </li>
  );
}

export default function StepPractice({ slug, step, prog, recordQuiz, taskAction }) {
  const data = quizFor(slug, step.id);
  const [open, setOpen] = useState(0); // 0 closed; a number starts a fresh attempt each time
  if (!data) return null;
  const { best, passed } = quizState(prog, step.id);
  const n = data.questions.length;
  const tasks = (data.tasks || []).map(normTask);
  const ids = tasks.map((_, i) => taskId(step.id, i));
  const tp = stepTaskProgress(tasks, prog.tasks, ids);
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
      {tasks.length > 0 && (
        <div className="stack g8" data-testid={`lp-tasks-${step.id}`}>
          <div className="lp-task-progress">
            <strong className="small">Hands-on tasks</strong>
            <span className="xs muted" data-testid={`lp-tasks-count-${step.id}`}>{tp.n} of {tp.m} done</span>
          </div>
          <span className="lp-bar" role="progressbar" aria-label="Hands-on tasks done" aria-valuemin={0} aria-valuemax={tp.m} aria-valuenow={tp.n}><span style={{ width: `${tp.pct}%` }} /></span>
          <span className="xs muted">Add proof of your work to finish a task. Done tasks can show on your Job Profile if you tick it.</span>
          <ul className="lp-tasks">
            {tasks.map((t, i) => <Task key={ids[i]} id={ids[i]} slug={slug} task={t} value={prog.tasks?.[ids[i]]} onAction={(a) => taskAction(ids[i], a)} />)}
          </ul>
        </div>
      )}
    </div>
  );
}
