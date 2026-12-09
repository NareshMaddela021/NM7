// nm7 Practice, Excel: one task (/me/practice/excel/:id) on the live sheet (pages/me/courses/LiveSheet.jsx): the task,
// the sheet, my formula, fill, Check (every result cell), the hint for the classic mistake, Download this sheet and the
// Google Sheets note. A right answer is saved to my account (lib/excel/store.js -> backend app/lessons/excel.py), which
// is what completes a lesson that links this task. Next task goes on in the same level.
import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { IcArrowLeft, IcArrowRight, IcCheckCircle } from '../../../components/icons';
import { LEVEL_KEY, PRACTICE_PATH, loadTasks, taskPath } from '../../../lib/excel/tasks';
import { saveTask, useExcel } from '../../../lib/excel/store';
import { useCourseT } from '../../../lib/lessons/strings';
import LiveSheet from '../courses/LiveSheet';
import '../../../styles/excel.css';

const CHIP = { easy: 'mchip-ok', medium: 'mchip-warn', hard: 'mchip-bad' };

export default function ExcelTask() {
  const { id } = useParams();
  const t = useCourseT();
  const x = useExcel();
  const [tasks, setTasks] = useState(null);
  const [save, setSave] = useState('idle'); // idle | saved | failed
  useEffect(() => { let on = true; loadTasks().then((ts) => on && setTasks(ts), () => on && setTasks([])); return () => { on = false; }; }, []);
  useEffect(() => setSave('idle'), [id]);
  if (!tasks) return <p className="muted" role="status">{t('xl.loading')}</p>;
  const k = tasks.findIndex((x2) => x2.id === id);
  const task = tasks[k];
  if (!task) {
    return (
      <div className="stack g12">
        <Link className="px-back" to={PRACTICE_PATH}><IcArrowLeft size={16} />{t('xl.practiceTitle')}</Link>
        <p className="mcard mcard-tight" role="alert">{t('xl.notHere')}</p>
      </div>
    );
  }
  const next = tasks.slice(k + 1).find((n) => n.level === task.level);
  const solved = x.solved.includes(task.id) || save === 'saved';
  const onRight = async (tries, formula) => {
    try { await saveTask(task.id, { formula, passed: true }); setSave('saved'); x.reload(); } catch { setSave('failed'); }
  };
  return (
    <div className="stack g16" data-testid="xl-taskpage">
      <Link className="px-back" to={PRACTICE_PATH} data-testid="xl-back"><IcArrowLeft size={16} />{t('xl.practiceTitle')}</Link>
      <header className="stack g8">
        <h1 className="display me-h1">{task.title}</h1>
        <div className="row g8 wrap">
          <span className={`mchip ${CHIP[task.level]}`}>{t(LEVEL_KEY[task.level])}</span>
          {solved && <span className="mchip mchip-ok" data-testid="xl-solved"><IcCheckCircle size={14} />{t('xl.solved')}</span>}
        </div>
      </header>
      <section className="mcard stack g12">
        <p className="small" data-testid="xl-task">{task.text}</p>
        <LiveSheet key={task.id} task={task} t={t} onRight={onRight} file={task.id} />
        {save === 'failed' && <p className="cx-feedback cx-feedback-wrong" role="alert">{t('xl.saveFailed')}</p>}
      </section>
      {next && <Link className="btn btn-outline" to={taskPath(next.id)} data-testid="xl-next">{t('xl.nextTask')}: {next.title}<IcArrowRight size={16} /></Link>}
    </div>
  );
}
