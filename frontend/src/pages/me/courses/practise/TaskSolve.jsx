// nm7 Courses (PR L7), Coding practice inside the lesson, for the courses whose practice is not SQL: each solves one of
// the lesson's practice items right there, on the same engine and with the same save as its Practice page, so a solve
// here counts in Practice too, once (the server keeps one record per item):
//   Excel   an Excel practice task on the live sheet (LiveSheet.jsx; saved by lib/excel/store saveTask)
//   Git     a Git practice task in the safe practice terminal (git/GitTerminal.jsx; lib/lessons/git/store saveGitTask)
//   Web     an API practice task on the request tester (RequestTester.jsx; the server checks and saves the request)
//   Aptitude and AI basics (and the web lessons' questions): a Placement aptitude question (lib/aptitude/store record)
// DSA's coding problems use the coding practice workspace itself (DsaSolve.jsx).
import { useEffect, useState } from 'react';
import { IcCheckCircle, IcHelp, IcInfo } from '../../../../components/icons';

const Loading = ({ t }) => <p className="muted" role="status">{t('cx.loadingProblems')}</p>;
const NotHere = () => <p className="mcard mcard-tight" role="alert">This task is not here yet.</p>;
const SolvedNote = () => <p className="cx-feedback cx-feedback-right" data-testid="ip-verdict" data-state="right"><IcCheckCircle size={18} /><span><strong>Correct, problem solved.</strong> It counts in Practice too.</span></p>;

/** Loads one item with `load(id)` (undefined while loading, null when it is not there). */
function useItem(load, id) {
  const [x, setX] = useState(undefined);
  useEffect(() => { let on = true; setX(undefined); load(id).then((v) => on && setX(v || null), () => on && setX(null)); return () => { on = false; }; }, [load, id]);
  return x;
}

const loadExcel = (id) => import('../../../../lib/excel/tasks').then((m) => m.loadTask(id));
export function ExcelSolve({ id, n, t, solved, onSolved, Sheet }) {
  const task = useItem(loadExcel, id);
  const [state, setState] = useState('idle'); // idle | saved | failed
  const [LiveSheet, setLiveSheet] = useState(() => Sheet || null);
  useEffect(() => { if (!LiveSheet) import('../LiveSheet').then((m) => setLiveSheet(() => m.default)); }, [LiveSheet]);
  if (task === undefined || !LiveSheet) return <Loading t={t} />;
  if (!task) return <NotHere />;
  const onRight = async (tries, formula) => {
    try { const { saveTask } = await import('../../../../lib/excel/store'); await saveTask(task.id, { formula, passed: true }); setState('saved'); onSolved?.(task.id); } catch { setState('failed'); }
  };
  return (
    <div className="ip-solve ip-solve-one stack g12" data-testid={`ip-solve-${n}`}>
      <h3 className="ip-title" data-testid="ip-title">{task.title}</h3>
      <p className="cx-narration" data-testid="ip-q">{task.text}</p>
      <LiveSheet key={task.id} task={task} t={t} onRight={onRight} solved={solved} file={task.id} />
      {state === 'saved' && <SolvedNote />}
      {state === 'failed' && <p className="cx-feedback cx-feedback-wrong" role="alert">{t('xl.saveFailed')}</p>}
    </div>
  );
}

const loadGit = (id) => import('../../../../lib/lessons/git/bank').then((m) => m.loadTask(id));
export function GitSolve({ id, n, t, solved, onSolved }) {
  const task = useItem(loadGit, id);
  const [state, setState] = useState('idle');
  const [Terminal, setTerminal] = useState(null);
  useEffect(() => { import('../git/GitTerminal').then((m) => setTerminal(() => m.default)); }, []);
  if (task === undefined || !Terminal) return <Loading t={t} />;
  if (!task) return <NotHere />;
  const onDone = async (tries, commands) => {
    try { const { saveGitTask } = await import('../../../../lib/lessons/git/store'); await saveGitTask(task.id, { commands, passed: true }); setState('saved'); onSolved?.(task.id); } catch { setState('failed'); }
  };
  return (
    <div className="ip-solve ip-solve-one stack g12" data-testid={`ip-solve-${n}`}>
      <h3 className="ip-title" data-testid="ip-title">{task.title}</h3>
      <p className="cx-narration" data-testid="ip-q">{task.text}</p>
      <Terminal key={task.id} task={task} t={t} onSolved={onDone} solvedBefore={!!solved} />
      {state === 'saved' && <SolvedNote />}
      {state === 'failed' && <p className="cx-feedback cx-feedback-wrong" role="alert">{t('gx.pr.saveFailed')}</p>}
    </div>
  );
}

const loadWeb = (id) => import('../../../../lib/lessons/web/bank').then((m) => m.taskById(id));
export function WebSolve({ id, n, t, solved, onSolved }) {
  const task = useItem(loadWeb, id);
  const [res, setRes] = useState(null); // { solved, hint }
  const [hint, setHint] = useState(false);
  const [parts, setParts] = useState(null);
  useEffect(() => { Promise.all([import('../RequestTester'), import('../../../../lib/lessons/web/judge')]).then(([a, b]) => setParts({ Tester: a.default, hintFor: b.hintFor })); }, []);
  if (task === undefined || !parts) return <Loading t={t} />;
  if (!task) return <NotHere />;
  const { Tester, hintFor } = parts;
  const onResult = (r) => {
    if (!r.verdict) { setRes({ solved: false, hint: hintFor(task, { error: r.error }) || t('wx.unknownHost') }); return; }
    if (r.solved) { setRes({ solved: true }); onSolved?.(task.id); return; }
    setRes({ solved: false, hint: hintFor(task, { ...r }) });
  };
  return (
    <div className="ip-solve ip-solve-one stack g12" data-testid={`ip-solve-${n}`}>
      <h3 className="ip-title" data-testid="ip-title">{task.title}</h3>
      <p className="cx-narration" data-testid="ip-q">{task.task}</p>
      <p className="xs muted">{t('wx.checkedOnSend')}</p>
      <div className="cx-controls"><button type="button" className="btn btn-outline" aria-expanded={hint} onClick={() => setHint((h) => !h)} data-testid="ip-hint"><IcHelp size={16} />{hint ? t('cx.hideHint') : t('cx.hint')}</button></div>
      {hint && <p className="cx-feedback cx-feedback-hint"><IcInfo size={18} /><span>{task.hint}</span></p>}
      <div aria-live="polite">
        {(res?.solved || (!res && solved)) && <SolvedNote />}
        {res && !res.solved && <p className="cx-feedback cx-feedback-hint" data-testid="ip-verdict" data-state="wrong"><IcInfo size={18} /><span><strong>Not yet.</strong> {res.hint || task.hint}</span></p>}
      </div>
      <Tester key={task.id} start={task.start} task={task.id} onResult={onResult} t={t} />
    </div>
  );
}

const loadApt = (id) => import('../../../../lib/aptitude').then(async (m) => (await m.loadTopic(m.topicOfId(id))).find((q) => q.id === id) || null);
/** A Placement aptitude question inside the lesson: the options, Check, right or Not yet with the explanation, Try
 *  again. The answer is saved as Placement aptitude saves it (lib/aptitude/store useTopicAnswers record). */
export function AptSolve({ id, n, t, solved, onSolved }) {
  const q = useItem(loadApt, id);
  const [lib, setLib] = useState(null);
  useEffect(() => { Promise.all([import('../../practice/aptitude/parts'), import('../../../../lib/aptitude/store'), import('../../../../lib/aptitude')]).then(([a, b, c]) => setLib({ ...a, useTopicAnswers: b.useTopicAnswers, topicOfId: c.topicOfId })); }, []);
  if (q === undefined || !lib) return <Loading t={t} />;
  if (!q) return <NotHere />;
  return <AptQuestion key={q.id} q={q} n={n} lib={lib} solved={solved} onSolved={onSolved} />;
}
function AptQuestion({ q, n, lib, solved, onSolved }) {
  const { QuestionBody, Options, Explain, useTopicAnswers, topicOfId } = lib;
  const { record } = useTopicAnswers(topicOfId(q.id));
  const [chosen, setChosen] = useState(null);
  const [checked, setChecked] = useState(false);
  const [at] = useState(() => Date.now());
  const right = checked && chosen === q.answer;
  const check = () => {
    if (chosen === null) return;
    setChecked(true);
    record(q.id, { choice: chosen, right: chosen === q.answer, seconds: Math.round((Date.now() - at) / 1000), hints: 0 });
    if (chosen === q.answer) onSolved?.(q.id);
  };
  return (
    <div className="ip-solve ip-solve-one stack g12" data-testid={`ip-solve-${n}`}>
      <QuestionBody q={q} />
      <Options q={q} chosen={chosen} onChoose={checked ? undefined : setChosen} locked={checked} result={checked} name={`ip${n}`} />
      <div className="cx-controls">
        {!checked && <button type="button" className="btn btn-signal" disabled={chosen === null} onClick={check} data-testid="ip-check">Check</button>}
        {checked && !right && <button type="button" className="btn btn-outline" onClick={() => { setChosen(null); setChecked(false); }} data-testid="ip-again">Try again</button>}
      </div>
      <div aria-live="polite">
        {right && <SolvedNote />}
        {checked && !right && <p className="cx-feedback cx-feedback-hint" data-testid="ip-verdict" data-state="wrong"><IcInfo size={18} /><span><strong>Not yet.</strong> Read why, then try again.</span></p>}
        {!checked && solved && <p className="cx-feedback cx-feedback-right" data-testid="ip-solved-before"><IcCheckCircle size={18} /><span>You solved this question.</span></p>}
      </div>
      {checked && <Explain q={q} chosen={chosen} />}
    </div>
  );
}
