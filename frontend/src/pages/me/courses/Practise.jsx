// nm7 Courses, Practise: the lesson's 3 existing nm7 SQL problems (content/sql/problems, the same problem pages and
// points as SQL practice), then the next lesson. All inside nm7.
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { IcArrowRight, IcCheckCircle, IcEdit } from '../../../components/icons';
import { LEVEL_NAME } from '../../../lib/coding';
import { useCoding } from '../../../lib/codingStore';
import { loadProblem } from '../../../lib/sql';
import { coursePath } from '../../../lib/lessons';

export default function Practise({ lesson, t, next, course, lessonPath }) {
  const [list, setList] = useState(null);
  const solved = new Set(useCoding().solved || []);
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
      {!list ? <p className="muted" role="status">Loading the problems...</p> : (
        <ul className="cx-problems">
          {list.map((p) => (
            <li key={p.id}>
              <Link to={`/me/practice/sql/${p.id}`} className="cx-problem" data-testid={`cx-problem-${p.id}`}>
                {solved.has(p.id) ? <IcCheckCircle size={18} label="Solved" /> : <IcEdit size={18} />}
                <span className="cx-problem-t">{p.title}</span>
                {p.level && <span className={`mchip mchip-${p.level === 'easy' ? 'ok' : p.level === 'medium' ? 'warn' : 'bad'}`}>{LEVEL_NAME[p.level]}</span>}
              </Link>
            </li>
          ))}
        </ul>
      )}
      <div className="cx-controls">
        {next
          ? <Link className="btn btn-ink" to={lessonPath(course.id, next.id)} data-testid="cx-next-lesson">{t('cx.nextLesson')}: {next.title}<IcArrowRight size={16} /></Link>
          : null}
        <Link className="btn btn-outline" to={coursePath(course.id)}>{t('cx.backCourse')}</Link>
      </div>
    </section>
  );
}
