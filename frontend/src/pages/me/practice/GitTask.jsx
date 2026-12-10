// nm7 Practice, Git: one task (/me/practice/git/:id) in the safe practice terminal (pages/me/courses/git/GitTerminal.jsx):
// the task, its goals, the terminal with the live commit graph, files and tracker, Hint and Reset, and the practice
// GitHub when the task has one. Every goal reached is saved to my account (lib/lessons/git/store.js -> backend
// app/lessons/gittasks.py), which is what completes a lesson that links this task. Next task goes on in the same level.
import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { IcArrowLeft, IcArrowRight, IcCheckCircle } from '../../../components/icons';
import { PRACTICE_PATH, loadTasks, taskPath } from '../../../lib/lessons/git/bank';
import { saveGitTask, useGitTasks } from '../../../lib/lessons/git/store';
import { useCourseT } from '../../../lib/lessons/strings';
import GitTerminal from '../courses/git/GitTerminal';

const CHIP = { easy: 'mchip-ok', medium: 'mchip-warn', hard: 'mchip-bad' };

export default function GitTask() {
  const { id } = useParams();
  const t = useCourseT();
  const g = useGitTasks();
  const [tasks, setTasks] = useState(null);
  const [save, setSave] = useState('idle'); // idle | saved | failed
  useEffect(() => { let on = true; loadTasks().then((ts) => on && setTasks(ts), () => on && setTasks([])); return () => { on = false; }; }, []);
  useEffect(() => setSave('idle'), [id]);
  if (!tasks) return <p className="muted" role="status">{t('gx.pr.loading')}</p>;
  const k = tasks.findIndex((x) => x.id === id);
  const task = tasks[k];
  if (!task) {
    return (
      <div className="stack g12">
        <Link className="px-back" to={PRACTICE_PATH}><IcArrowLeft size={16} />{t('gx.pr.back')}</Link>
        <p className="mcard mcard-tight" role="alert">{t('gx.pr.notHere')}</p>
      </div>
    );
  }
  const next = tasks.slice(k + 1).find((n) => n.level === task.level);
  const solved = g.solved.includes(task.id) || save === 'saved';
  const onSolved = async (n, commands) => {
    try { await saveGitTask(task.id, { commands, passed: true }); setSave('saved'); g.reload(); } catch { setSave('failed'); }
  };
  return (
    <div className="stack g16" data-testid="gx-taskpage">
      <Link className="px-back" to={PRACTICE_PATH} data-testid="gx-back"><IcArrowLeft size={16} />{t('gx.pr.back')}</Link>
      <header className="stack g8">
        <h1 className="display me-h1">{task.title}</h1>
        <div className="row g8 wrap">
          <span className={`mchip ${CHIP[task.level]}`}>{t(`gx.level.${task.level}`)}</span>
          {solved && <span className="mchip mchip-ok" data-testid="gx-task-solved"><IcCheckCircle size={14} />{t('gx.pr.solved')}</span>}
        </div>
      </header>
      <section className="mcard stack g12">
        <p className="small" data-testid="gx-task">{task.text}</p>
        <GitTerminal key={task.id} task={task} t={t} onSolved={onSolved} solvedBefore={solved} />
        {save === 'failed' && <p className="cx-feedback cx-feedback-wrong" role="alert">{t('gx.pr.saveFailed')}</p>}
      </section>
      {next && <Link className="btn btn-outline" to={taskPath(next.id)} data-testid="gx-next">{t('gx.pr.next')}: {next.title}<IcArrowRight size={16} /></Link>}
    </div>
  );
}
