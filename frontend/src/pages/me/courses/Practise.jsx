// nm7 Courses, Practise: the lesson's 3 existing nm7 SQL problems (content/sql/problems, the same problem pages and
// points as SQL practice), each with Solve, which opens the normal SQL problem page. Solving at least 1 completes the
// lesson (LessonPage.jsx shows the completion box; the server checks the solve too). All inside nm7.
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { IcArrowRight, IcCheckCircle, IcEdit } from '../../../components/icons';
import { LEVEL_NAME } from '../../../lib/coding';
import { loadProblem } from '../../../lib/sql';

export default function Practise({ lesson, t, solved }) {
  const [list, setList] = useState(null);
  const done = new Set(solved || []);
  useEffect(() => {
    let on = true;
    Promise.all(lesson.practice.map((id) => loadProblem(id).catch(() => null)))
      .then((ps) => on && setList(ps.map((x, k) => x || { id: lesson.practice[k], title: lesson.practice[k] })));
    return () => { on = false; };
  }, [lesson]);
  return (
    <section className="mcard cx-practise" aria-labelledby="cx-pr-h">
      <h2 className="mcard-title" id="cx-pr-h">{t('cx.practise')}</h2>
      <p className="small muted">{t('cx.practiseSub')}</p>
      {!list ? <p className="muted" role="status">{t('cx.loadingProblems')}</p> : (
        <ul className="cx-problems">
          {list.map((p) => {
            const isSolved = done.has(p.id);
            return (
              <li key={p.id} className="cx-problem" data-solved={isSolved || undefined} data-testid={`cx-problem-${p.id}`}>
                {isSolved ? <IcCheckCircle size={18} label={t('cx.solved')} /> : <IcEdit size={18} />}
                <span className="cx-problem-t">{p.title}</span>
                {p.level && <span className={`mchip mchip-${p.level === 'easy' ? 'ok' : p.level === 'medium' ? 'warn' : 'bad'}`}>{LEVEL_NAME[p.level]}</span>}
                <Link className={`btn ${isSolved ? 'btn-outline' : 'btn-ink'}`} to={`/me/practice/sql/${p.id}`} data-testid={`cx-solve-${p.id}`}>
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
