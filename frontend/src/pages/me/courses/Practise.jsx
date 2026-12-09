// nm7 Courses, Practise: the lesson's 3 existing nm7 problems, each with Solve, which opens the normal problem page:
// SQL problems (content/sql/problems) for the SQL course, Coding practice problems from the matching topic
// (content/coding/problems) for DSA, visually, Placement aptitude questions (content/aptitude, opened on the topic page
// at that question) for Aptitude, visually, with the same pages and points as practice. Solving at least 1
// completes the lesson (LessonPage.jsx shows the completion box; the server checks the solve too). All inside nm7.
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { IcArrowRight, IcCheckCircle, IcEdit } from '../../../components/icons';
import { LEVEL_NAME, problemById } from '../../../lib/coding';
import { loadProblem } from '../../../lib/sql';
import { loadTopic, topicOfId } from '../../../lib/aptitude';

/** A Placement aptitude question as a Practise row: its first words as the title, opened at that question. */
const aptRow = async (id) => {
  const q = (await loadTopic(topicOfId(id))).find((x) => x.id === id);
  if (!q) return null;
  const words = q.text.replace(/\*\*/g, '').split(/\s+/);
  return { id, level: q.level, title: words.length > 14 ? `${words.slice(0, 14).join(' ')}...` : words.join(' ') };
};
const SUB = { dsa: 'dx.practiseSub', aptitude: 'ax.practiseSub' };
const linkTo = (course, id) => (course === 'aptitude' ? `/me/practice/aptitude/${topicOfId(id)}?q=${id}` : `/me/practice/${course === 'dsa' ? 'coding' : 'sql'}/${id}`);

export default function Practise({ lesson, t, solved }) {
  const [list, setList] = useState(null);
  const done = new Set(solved || []);
  const coding = lesson.course === 'dsa';
  useEffect(() => {
    let on = true;
    const load = lesson.course === 'aptitude' ? (id) => aptRow(id).catch(() => null) : coding ? (id) => Promise.resolve(problemById(id)) : (id) => loadProblem(id).catch(() => null);
    Promise.all(lesson.practice.map(load))
      .then((ps) => on && setList(ps.map((x, k) => x || { id: lesson.practice[k], title: lesson.practice[k] })));
    return () => { on = false; };
  }, [lesson, coding]);
  return (
    <section className="mcard cx-practise" aria-labelledby="cx-pr-h">
      <h2 className="mcard-title" id="cx-pr-h">{t('cx.practise')}</h2>
      <p className="small muted">{t(SUB[lesson.course] || 'cx.practiseSub')}</p>
      {!list ? <p className="muted" role="status">{t('cx.loadingProblems')}</p> : (
        <ul className="cx-problems">
          {list.map((p) => {
            const isSolved = done.has(p.id);
            return (
              <li key={p.id} className="cx-problem" data-solved={isSolved || undefined} data-testid={`cx-problem-${p.id}`}>
                {isSolved ? <IcCheckCircle size={18} label={t('cx.solved')} /> : <IcEdit size={18} />}
                <span className="cx-problem-t">{p.title}</span>
                {p.level && <span className={`mchip mchip-${p.level === 'easy' ? 'ok' : p.level === 'medium' ? 'warn' : 'bad'}`}>{LEVEL_NAME[p.level]}</span>}
                <Link className={`btn ${isSolved ? 'btn-outline' : 'btn-ink'}`} to={linkTo(lesson.course, p.id)} data-testid={`cx-solve-${p.id}`}>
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
