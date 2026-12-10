// nm7 Practice, Git (/me/practice/git): the Git task bank (lib/lessons/git/bank.js), how many I solved, and each task
// with Solve (the practice terminal page). "New to Git? Take the course" opens Git and GitHub basics. Free, signed
// in, all inside nm7: the terminal is a pretend Git in the browser, nothing touches a real computer or GitHub.
import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { IcArrowRight, IcCheckCircle, IcEdit } from '../../../components/icons';
import { loadTasks, taskPath } from '../../../lib/lessons/git/bank';
import { useGitTasks } from '../../../lib/lessons/git/store';
import { useCourseT } from '../../../lib/lessons/strings';
import { coursePath } from '../../../lib/lessons';
import '../../../styles/gitcourse.css';

const CHIP = { easy: 'mchip-ok', medium: 'mchip-warn', hard: 'mchip-bad' };

export default function GitHome() {
  const t = useCourseT();
  const g = useGitTasks();
  const solved = useMemo(() => new Set(g.solved), [g.solved]);
  const [tasks, setTasks] = useState(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => { let on = true; loadTasks().then((ts) => on && setTasks(ts), () => on && setFailed(true)); return () => { on = false; }; }, []);
  const done = (tasks || []).filter((k) => solved.has(k.id)).length;
  return (
    <div className="stack g20">
      <MeHead title={t('gx.pr.title')} sub={t('gx.pr.sub')} />
      <Link className="small px-course-link" to={coursePath('git')} data-testid="gx-course">{t('gx.pr.course')}<IcArrowRight size={14} /></Link>
      {failed && <p className="error" role="alert">{t('gx.pr.notHere')}</p>}
      {!tasks && !failed && <p className="muted" role="status">{t('gx.pr.loading')}</p>}
      {tasks && <p className="small muted" data-testid="gx-progress">{t('gx.pr.count', { done, n: tasks.length })}</p>}
      {tasks && (
        <ul className="cx-problems gx-tasks" data-testid="gx-tasks">
          {tasks.map((k) => (
            <li key={k.id} className="cx-problem" data-solved={solved.has(k.id) || undefined} data-testid={`gx-row-${k.id}`}>
              {solved.has(k.id) ? <IcCheckCircle size={18} label={t('gx.pr.solved')} /> : <IcEdit size={18} />}
              <span className="cx-problem-t">{k.title}</span>
              <span className={`mchip ${CHIP[k.level]}`}>{t(`gx.level.${k.level}`)}</span>
              <Link className={`btn btn-sm ${solved.has(k.id) ? 'btn-outline' : 'btn-ink'}`} to={taskPath(k.id)} data-testid={`gx-open-${k.id}`}>{solved.has(k.id) ? t('gx.pr.solved') : t('cx.solve')}<IcArrowRight size={14} /></Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
