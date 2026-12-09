// nm7 Practice, Excel (/me/practice/excel?level=): the Excel task bank (lib/excel/tasks.js), Easy / Medium / Hard
// chips, how many I solved, and each task with Solve (the live-sheet task page). "New to Excel? Take the course" opens
// Excel for data analysts. Free, signed in, all inside nm7.
import { useEffect, useMemo, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { IcArrowRight, IcCheckCircle, IcEdit } from '../../../components/icons';
import { LEVELS, LEVEL_KEY, loadTasks, taskPath } from '../../../lib/excel/tasks';
import { useExcel } from '../../../lib/excel/store';
import { useCourseT } from '../../../lib/lessons/strings';
import { coursePath } from '../../../lib/lessons';
import '../../../styles/excel.css';

const CHIP = { easy: 'mchip-ok', medium: 'mchip-warn', hard: 'mchip-bad' };

export default function ExcelHome() {
  const t = useCourseT();
  const [params, setParams] = useSearchParams();
  const level = LEVELS.includes(params.get('level')) ? params.get('level') : 'all';
  const x = useExcel();
  const solved = useMemo(() => new Set(x.solved), [x.solved]);
  const [tasks, setTasks] = useState(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => { let on = true; loadTasks().then((ts) => on && setTasks(ts), () => on && setFailed(true)); return () => { on = false; }; }, []);
  const shown = (tasks || []).filter((k) => level === 'all' || k.level === level);
  const done = (tasks || []).filter((k) => solved.has(k.id)).length;
  const pick = (l) => setParams(l === 'all' ? {} : { level: l }, { replace: true });
  return (
    <div className="stack g20">
      <MeHead title={t('xl.practiceTitle')} sub={t('xl.practiceSub')} />
      <div className="row g12 wrap between">
        <div className="xl-levels" role="group" aria-label={t('xl.levels')}>
          {['all', ...LEVELS].map((l) => (
            <button key={l} type="button" className="btn btn-outline btn-sm" aria-pressed={level === l} onClick={() => pick(l)} data-testid={`xl-level-${l}`}>{t(l === 'all' ? 'xl.all' : LEVEL_KEY[l])}</button>
          ))}
        </div>
        <Link className="small px-course-link" to={coursePath('excel')} data-testid="xl-course">{t('xl.takeCourse')}<IcArrowRight size={14} /></Link>
      </div>
      {failed && <p className="error" role="alert">{t('xl.notHere')}</p>}
      {!tasks && !failed && <p className="muted" role="status">{t('xl.loading')}</p>}
      {tasks && <p className="small muted" data-testid="xl-progress">{t('xl.solvedN', { d: done, n: tasks.length })}</p>}
      {tasks && !shown.length && <p className="muted">{t('xl.none')}</p>}
      {shown.length > 0 && (
        <ul className="xl-tasks" data-testid="xl-tasks">
          {shown.map((k) => (
            <li key={k.id} className="xl-taskrow" data-solved={solved.has(k.id) || undefined} data-testid={`xl-row-${k.id}`}>
              {solved.has(k.id) ? <IcCheckCircle size={18} label={t('xl.solved')} /> : <IcEdit size={18} />}
              <span className="xl-tt">{k.title}</span>
              <span className={`mchip ${CHIP[k.level]}`}>{t(LEVEL_KEY[k.level])}</span>
              <Link className={`btn btn-sm ${solved.has(k.id) ? 'btn-outline' : 'btn-ink'}`} to={taskPath(k.id)} data-testid={`xl-open-${k.id}`}>{solved.has(k.id) ? t('xl.solved') : t('xl.solve')}<IcArrowRight size={14} /></Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
