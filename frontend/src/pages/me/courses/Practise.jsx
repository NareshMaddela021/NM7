// nm7 Courses, Practise: the lesson's 3 existing nm7 problems, each with Solve, which opens the normal problem page:
// SQL problems (content/sql/problems) for the SQL course, Coding practice problems from the matching topic
// (content/coding/problems) for DSA, visually, with the same pages and points as practice. Solving at least 1
// AI basics for everyone links 3 Placement aptitude AI literacy questions (content/aptitude/questions/ai-literacy.json),
// each opening its question page; a right answer there counts as solved. Solving at least 1 completes the lesson (LessonPage.jsx shows the completion box; the server checks the solve too). All inside nm7.
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { IcArrowRight, IcCheckCircle, IcEdit } from '../../../components/icons';
import { LEVEL_NAME, problemById } from '../../../lib/coding';
import { loadProblem } from '../../../lib/sql';
import { loadTopic } from '../../../lib/aptitude';

export default function Practise({ lesson, t, solved }) {
  const [list, setList] = useState(null);
  const done = new Set(solved || []);
  const coding = lesson.course === 'dsa';
  const apt = lesson.scene === 'ai'; // AI literacy questions (Placement aptitude)
  useEffect(() => {
    let on = true;
    const questions = apt ? loadTopic(lesson.topic).catch(() => []) : null;
    const asProblem = (q) => q && { id: q.id, title: q.text, level: q.level };
    const load = apt ? (id) => questions.then((qs) => asProblem(qs.find((q) => q.id === id)))
      : coding ? (id) => Promise.resolve(problemById(id)) : (id) => loadProblem(id).catch(() => null);
    Promise.all(lesson.practice.map(load))
      .then((ps) => on && setList(ps.map((x, k) => x || { id: lesson.practice[k], title: lesson.practice[k] })));
    return () => { on = false; };
  }, [lesson, coding, apt]);
  return (
    <section className="mcard cx-practise" aria-labelledby="cx-pr-h">
      <h2 className="mcard-title" id="cx-pr-h">{t('cx.practise')}</h2>
      <p className="small muted">{t(apt ? 'ai.practiseSub' : coding ? 'dx.practiseSub' : 'cx.practiseSub')}</p>
      {!list ? <p className="muted" role="status">{t('cx.loadingProblems')}</p> : (
        <ul className="cx-problems">
          {list.map((p) => {
            const isSolved = done.has(p.id);
            return (
              <li key={p.id} className="cx-problem" data-solved={isSolved || undefined} data-testid={`cx-problem-${p.id}`}>
                {isSolved ? <IcCheckCircle size={18} label={t('cx.solved')} /> : <IcEdit size={18} />}
                <span className="cx-problem-t">{p.title}</span>
                {p.level && <span className={`mchip mchip-${p.level === 'easy' ? 'ok' : p.level === 'medium' ? 'warn' : 'bad'}`}>{LEVEL_NAME[p.level]}</span>}
                <Link className={`btn ${isSolved ? 'btn-outline' : 'btn-ink'}`} to={apt ? `/me/practice/aptitude/${lesson.topic}?q=${p.id}` : `/me/practice/${coding ? 'coding' : 'sql'}/${p.id}`} data-testid={`cx-solve-${p.id}`}>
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
