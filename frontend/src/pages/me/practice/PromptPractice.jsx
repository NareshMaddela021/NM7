// nm7 Practice: Prompt practice (/me/practice/prompts and /me/practice/prompts/<task>), part of nm7 Courses I2 next to
// AI basics for everyone. The list: my x of 60 solved, chips per kind (choose the better prompt, pick the missing
// instruction, fix the weak prompt) and the tasks with a Solved mark. A task: the situation, the prompt (for missing
// and fix), the options and Check. The server marks the answer (lib/prompts.js answerTask; the browser has no answers):
// right shows why and opens Next; wrong shows a hint and Try again. The prompting lessons of the course are linked
// (only live ones). Every task and check is pre-written: no AI is called. English only, like the practice pages.
// PR D1: Prompt practice and Prompt challenges are one track, Prompts: this page with tabs Quick drills (the tasks)
// and Real-work challenges (?tab=challenges: the roles, PromptChallenges.jsx; the old address opens it).
import { Suspense, lazy, useState } from 'react';
import { Link, useParams, useSearchParams } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { IcArrowLeft, IcArrowRight, IcBook, IcCheck, IcRefresh, IcX } from '../../../components/icons';
import { KINDS, KIND_IDS, POINTS_PER_TASK, PROMPTS_BASE, TASKS, TOTAL, answerTask, nextTask, taskById, taskPath, usePrompts } from '../../../lib/prompts';
import { promptLessons } from '../../../lib/lessons/ai/links';
import { coursePath } from '../../../lib/lessons';
import { Level } from './PracticeHome';
import { Options } from './aptitude/parts';
import PageTabs from '../PageTabs';
import { PROMPT_CHALLENGES_PATH } from '../../../lib/promptChallenges/links';
import '../../../styles/practice.css';

const ChallengeRoles = lazy(() => import('./PromptChallenges').then((m) => ({ default: m.ChallengeRoles })));
/** The two tabs of Prompts. */
export const PROMPT_TABS = [
  { id: 'drills', to: PROMPTS_BASE, text: 'Quick drills' },
  { id: 'challenges', to: PROMPT_CHALLENGES_PATH, text: 'Real-work challenges' },
];

const COURSE = 'ai';

/** The prompting lessons behind a kind: "Learn it: <lesson>" links (live lessons only). */
export function PromptLessons({ kind, testid = 'pp-lessons' }) {
  const lessons = promptLessons(kind);
  if (!lessons.length) return null;
  return (
    <p className="small row g8 wrap" data-testid={testid}>
      <IcBook size={16} />
      {lessons.map((l) => <Link key={l.id} to={l.to} data-testid={`pp-lesson-${l.id}`}>Learn it: {l.title}</Link>)}
    </p>
  );
}

function Prompts() {
  const [params] = useSearchParams();
  const tab = params.get('tab') === 'challenges' ? 'challenges' : 'drills';
  return (
    <div className="stack g16">
      <Link className="px-back" to="/me/practice"><IcArrowLeft size={16} />Practice</Link>
      <MeHead title="Prompts" sub={tab === 'challenges' ? `Write prompts for real work tasks, see the exact token count and check them against a checklist. No AI is used.` : `${TOTAL} short tasks: choose the better prompt, pick the missing instruction, fix the weak one. Checked on nm7, ${POINTS_PER_TASK} points each the first time.`} />
      <PageTabs label="Prompts" tabs={PROMPT_TABS} value={tab} testid="prompt-tabs" />
      {tab === 'challenges' ? <Suspense fallback={<p className="muted" role="status">Loading the challenges...</p>}><ChallengeRoles /></Suspense> : <TaskList />}
    </div>
  );
}

function TaskList() {
  const { answers, solved, error } = usePrompts();
  const [params, setParams] = useSearchParams();
  const kind = KIND_IDS.includes(params.get('kind')) ? params.get('kind') : 'all';
  const shown = TASKS.filter((t) => kind === 'all' || t.kind === kind);
  return (
    <div className="stack g16">
      <div className="stack g4">
        <span className="small" data-testid="pp-progress"><strong>{solved}/{TOTAL}</strong> solved</span>
        <span className="px-bar" role="progressbar" aria-valuenow={solved} aria-valuemin={0} aria-valuemax={TOTAL} aria-label="Prompt practice: solved"><span style={{ width: `${Math.round((solved / TOTAL) * 100)}%` }} /></span>
      </div>
      {error && <p className="error" role="alert">{error}</p>}
      <Link className="small px-course-link" to={coursePath(COURSE)} data-testid="pp-course">New to prompting? Take AI basics for everyone<IcArrowRight size={14} /></Link>
      <div className="px-chips" role="group" aria-label="Kind of task">
        {[['all', 'All'], ...KIND_IDS.map((k) => [k, KINDS[k]])].map(([k, l]) => (
          <button key={k} type="button" className="chip" aria-pressed={kind === k} onClick={() => setParams(k === 'all' ? {} : { kind: k }, { replace: true })} data-testid={`pp-chip-${k}`}>{l}</button>
        ))}
      </div>
      {kind !== 'all' && <PromptLessons kind={kind} />}
      <ol className="px-list" aria-label="Prompt tasks">
        {shown.map((t, k) => (
          <li key={t.id}>
            <Link className="px-row" to={taskPath(t.id)} data-testid={`pp-task-${t.id}`}>
              <span className="small muted">{k + 1}</span>
              <span className="small">{t.situation}<span className="xs muted"> · {KINDS[t.kind]}</span></span>
              <Level level={t.level} />
              {answers[t.id]?.solved ? <span className="px-solved"><IcCheck size={14} />Solved</span> : <span />}
            </Link>
          </li>
        ))}
      </ol>
    </div>
  );
}

function Task({ task }) {
  const { answers, mark } = usePrompts();
  const [chosen, setChosen] = useState(null);
  const [reply, setReply] = useState(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const next = nextTask(task.id);
  const check = async () => {
    if (chosen === null || busy) return;
    setBusy(true); setErr('');
    try {
      const r = await answerTask(task.id, chosen);
      setReply(r); mark(task.id, r);
    } catch (e) { setErr(e?.message || 'Could not check your answer. Try again.'); }
    setBusy(false);
  };
  const again = () => { setChosen(null); setReply(null); };
  const q = { options: task.options, answer: reply?.right ? reply.answer : -1 };
  return (
    <div className="stack g16">
      <Link className="px-back" to={`${PROMPTS_BASE}?kind=${task.kind}`}><IcArrowLeft size={16} />Prompts</Link>
      <article className="px-card ap-card" aria-labelledby="pp-title" data-testid="pp-question">
        <div className="ap-q-head">
          <h1 className="ap-q-title" id="pp-title">{KINDS[task.kind]}</h1>
          <Level level={task.level} />
          {(answers[task.id]?.solved || reply?.solved) && <span className="px-solved"><IcCheck size={14} />Solved</span>}
        </div>
        <p className="ap-text" data-testid="pp-situation">{task.situation}</p>
        {task.prompt && (
          <div className="stack g4">
            <strong className="small">{task.kind === 'fix' ? 'The weak prompt' : 'The prompt so far'}</strong>
            <p className="px-note" data-testid="pp-prompt">{task.prompt}</p>
          </div>
        )}
        <strong className="small">{task.kind === 'better' ? 'Which prompt is better?' : task.kind === 'missing' ? 'Which instruction should you add?' : 'Which rewrite fixes it best?'}</strong>
        <Options q={q} chosen={chosen} onChoose={(k) => { setChosen(k); setErr(''); }} locked={!!reply} result={!!reply} name="pp" />
        {err && <p className="error" role="alert" data-testid="pp-error">{err}</p>}
        <div className="px-actions">
          {!reply && <button type="button" className="btn btn-signal" disabled={chosen === null || busy} onClick={check} data-testid="pp-check">Check answer</button>}
          {reply && !reply.right && <button type="button" className="btn btn-outline" onClick={again} data-testid="pp-again"><IcRefresh size={16} />Try again</button>}
          {next && <Link className={`btn ${reply?.right ? 'btn-signal' : 'btn-outline'}`} to={taskPath(next.id)} data-testid="pp-next">Next task<IcArrowRight size={16} /></Link>}
        </div>
        {reply && (
          <div aria-live="polite" className="stack g8">
            <p className={`px-note ${reply.right ? 'ok' : 'ap-bad'}`} data-testid="pp-verdict">
              {reply.right ? <><IcCheck size={16} /> Right. </> : <><IcX size={16} /> Not this one. </>}
              {reply.right && reply.points > 0 && <span className="small">+{reply.points} points</span>}
            </p>
            <p className="small" data-testid={reply.right ? 'pp-why' : 'pp-hint'}>{reply.right ? reply.why : `Hint: ${reply.hint}`}</p>
          </div>
        )}
        <PromptLessons kind={task.kind} />
      </article>
    </div>
  );
}

export default function PromptPractice() {
  const { id } = useParams();
  if (!id) return <Prompts />;
  const task = taskById(id);
  if (!task) {
    return (
      <div className="stack g16">
        <Link className="px-back" to={PROMPTS_BASE}><IcArrowLeft size={16} />Prompts</Link>
        <p>This task isn&apos;t here. <Link to={PROMPTS_BASE}>See all tasks</Link></p>
      </div>
    );
  }
  return <Task key={task.id} task={task} />;
}
