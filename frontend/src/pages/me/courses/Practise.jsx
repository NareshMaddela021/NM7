// nm7 Courses, Practise: the lesson's 3 existing nm7 problems, each with Solve, which opens the normal problem page:
// SQL problems (content/sql/problems) for the SQL course, Coding practice problems from the matching topic
// (content/coding/problems) for DSA, visually, with the same pages and points as practice; API practice tasks for How
// the web works and APIs (WebPractise.jsx). Solving at least 1
// completes the lesson (LessonPage.jsx shows the completion box; the server checks the solve too). All inside nm7.
// Excel for data analysts: 3 Excel practice tasks (content/excel/tasks, the live-sheet task page /me/practice/excel/<id>).
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { IcArrowRight, IcCheckCircle, IcEdit } from '../../../components/icons';
import { LEVEL_NAME } from '../../../lib/codingLite';
import { loadProblem } from '../../../lib/sql';
import { loadTask, taskPath } from '../../../lib/excel/tasks';
import WebPractise from './WebPractise';

export default function Practise(props) {
  return props.lesson.course === 'web' ? <WebPractise {...props} /> : <ProblemPractise {...props} />;
}

function ProblemPractise({ lesson, t, solved }) {
  const [list, setList] = useState(null);
  const done = new Set(solved || []);
  const coding = lesson.course === 'dsa';
  const excel = lesson.course === 'excel';
  useEffect(() => {
    let on = true;
    const load = coding
      ? (id) => import('../../../lib/coding').then((m) => m.problemById(id)).catch(() => null) // the coding problems (several MB) load only here
      : excel ? (id) => loadTask(id).catch(() => null) : (id) => loadProblem(id).catch(() => null);
    Promise.all(lesson.practice.map(load))
      .then((ps) => on && setList(ps.map((x, k) => x || { id: lesson.practice[k], title: lesson.practice[k] })));
    return () => { on = false; };
  }, [lesson, coding, excel]);
  return (
    <section className="mcard cx-practise" aria-labelledby="cx-pr-h">
      <h2 className="mcard-title" id="cx-pr-h">{t('cx.practise')}</h2>
      <p className="small muted">{t(coding ? 'dx.practiseSub' : excel ? 'xl.practiseSub' : 'cx.practiseSub')}</p>
      {!list ? <p className="muted" role="status">{t('cx.loadingProblems')}</p> : (
        <ul className="cx-problems">
          {list.map((p) => {
            const isSolved = done.has(p.id);
            return (
              <li key={p.id} className="cx-problem" data-solved={isSolved || undefined} data-testid={`cx-problem-${p.id}`}>
                {isSolved ? <IcCheckCircle size={18} label={t('cx.solved')} /> : <IcEdit size={18} />}
                <span className="cx-problem-t">{p.title}</span>
                {p.level && <span className={`mchip mchip-${p.level === 'easy' ? 'ok' : p.level === 'medium' ? 'warn' : 'bad'}`}>{LEVEL_NAME[p.level]}</span>}
                <Link className={`btn ${isSolved ? 'btn-outline' : 'btn-ink'}`} to={excel ? taskPath(p.id) : `/me/practice/${coding ? 'coding' : 'sql'}/${p.id}`} data-testid={`cx-solve-${p.id}`}>
                  {isSolved ? t('cx.solved') : t('cx.solve')}<IcArrowRight size={14} />
                </Link>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
