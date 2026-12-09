// nm7 Practice, API practice (How the web works and APIs): the bank of small tasks on nm7's practice API
// (/me/practice/api, by level, with my solves) and one task (/me/practice/api/:id): the task, a hint, and the request
// tester. Each Send goes to the server with the task id; the server runs it on my sandbox, checks it against the task
// (backend app/practice_api/judge.py) and saves a pass, which is what lets a lesson complete. From a lesson
// (?lesson=<id>), Back goes to that lesson's Practise.
import { useEffect, useState } from 'react';
import { Link, useParams, useSearchParams } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { IcArrowLeft, IcArrowRight, IcCheckCircle, IcEdit, IcHelp, IcInfo } from '../../../components/icons';
import { LEVELS, loadBank } from '../../../lib/lessons/web/bank';
import { useApiPractice } from '../../../lib/lessons/web/tester';
import { hintFor } from '../../../lib/lessons/web/judge';
import { lessonInfo, lessonPath } from '../../../lib/lessons';
import { useCourseT } from '../../../lib/lessons/strings';
import RequestTester from '../courses/RequestTester';
import '../../../styles/courses.css';
import '../../../styles/practice.css';
import '../../../styles/web-course.css';

const LEVEL_CHIP = { easy: 'mchip-ok', medium: 'mchip-warn', hard: 'mchip-bad' };

function useBank() {
  const [bank, setBank] = useState(null);
  useEffect(() => { let on = true; loadBank().then((b) => on && setBank(b), () => on && setBank([])); return () => { on = false; }; }, []);
  return bank;
}

export default function ApiPractice() {
  const t = useCourseT();
  const bank = useBank();
  const { solved } = useApiPractice(true);
  const done = new Set(solved);
  return (
    <div className="stack g20">
      <MeHead title={t('wx.apiPractice')} sub={t('wx.apiPracticeSub')} />
      {!bank ? <p className="muted" role="status">{t('cx.loadingProblems')}</p> : LEVELS.map((lv) => {
        const tasks = bank.filter((x) => x.level === lv);
        if (!tasks.length) return null;
        return (
          <section key={lv} className="mcard" aria-labelledby={`wx-lv-${lv}`} data-testid={`wx-level-${lv}`}>
            <div className="row g8 between"><h2 className="mcard-title" id={`wx-lv-${lv}`}>{t(`wx.level.${lv}`)}</h2><span className="xs muted">{t('wx.solvedN', { d: tasks.filter((x) => done.has(x.id)).length, n: tasks.length })}</span></div>
            <ul className="cx-problems">
              {tasks.map((p) => (
                <li key={p.id} className="cx-problem" data-solved={done.has(p.id) || undefined}>
                  {done.has(p.id) ? <IcCheckCircle size={18} label={t('cx.solved')} /> : <IcEdit size={18} />}
                  <span className="cx-problem-t">{p.title}</span>
                  <Link className={`btn ${done.has(p.id) ? 'btn-outline' : 'btn-ink'}`} to={`/me/practice/api/${p.id}`} data-testid={`wx-open-${p.id}`}>{done.has(p.id) ? t('cx.solved') : t('cx.solve')}<IcArrowRight size={14} /></Link>
                </li>
              ))}
            </ul>
          </section>
        );
      })}
    </div>
  );
}

export function ApiTask() {
  const t = useCourseT();
  const { id } = useParams();
  const [params] = useSearchParams();
  const bank = useBank();
  const api = useApiPractice(true);
  const [res, setRes] = useState(null); // { solved, hint }
  const [hint, setHint] = useState(false);
  const from = lessonInfo('web', params.get('lesson') || '');
  const back = from?.live ? { to: lessonPath('web', from.id), text: from.title } : { to: '/me/practice/api', text: t('wx.allTasks') };
  if (!bank) return <p className="muted" role="status">{t('cx.loadingProblems')}</p>;
  const task = bank.find((x) => x.id === id);
  if (!task) {
    return (
      <div className="stack g12">
        <Link className="px-back" to="/me/practice/api"><IcArrowLeft size={16} />{t('wx.allTasks')}</Link>
        <p className="mcard mcard-tight" role="alert">{t('wx.taskNotHere')}</p>
      </div>
    );
  }
  const solvedBefore = api.solved.includes(task.id);
  const onResult = (r) => {
    if (!r.verdict) { setRes({ solved: false, hint: hintFor(task, { error: r.error }) || t('wx.unknownHost') }); return; }
    if (r.solved) { setRes({ solved: true }); api.reload(); return; }
    setRes({ solved: false, hint: hintFor(task, { ...r }) });
  };
  return (
    <div className="stack g16">
      <Link className="px-back" to={back.to} data-testid="wx-task-back"><IcArrowLeft size={16} />{back.text}</Link>
      <section className="mcard cx-try" aria-labelledby="wx-task-h">
        <div className="row g8 wrap">
          <h1 className="mcard-title" id="wx-task-h">{task.title}</h1>
          <span className={`mchip ${LEVEL_CHIP[task.level]}`}>{t(`wx.level.${task.level}`)}</span>
          {(solvedBefore || res?.solved) && <span className="mchip mchip-ok" data-testid="wx-task-solved-chip"><IcCheckCircle size={14} />{t('cx.solved')}</span>}
        </div>
        <p className="cx-narration" data-testid="wx-task">{task.task}</p>
        <p className="xs muted">{t('wx.checkedOnSend')}</p>
        <div className="cx-controls">
          <button type="button" className="btn btn-outline" aria-expanded={hint} onClick={() => setHint((h) => !h)} data-testid="cx-hint"><IcHelp size={16} />{hint ? t('cx.hideHint') : t('cx.hint')}</button>
        </div>
        {hint && <p className="cx-feedback cx-feedback-hint" data-testid="cx-hint-text"><IcInfo size={18} /><span>{task.hint}</span></p>}
        <div aria-live="polite">
          {res?.solved && <p className="cx-feedback cx-feedback-right" data-testid="wx-task-right"><IcCheckCircle size={18} /><span><strong>{t('wx.solvedTask')}</strong></span></p>}
          {res && !res.solved && <p className="cx-feedback cx-feedback-hint" data-testid="wx-task-hint"><IcInfo size={18} /><span>{t('wx.notYet')} {res.hint || task.hint}</span></p>}
        </div>
        <RequestTester key={task.id} start={task.start} task={task.id} onResult={onResult} t={t} />
      </section>
    </div>
  );
}
