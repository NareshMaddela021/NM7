// nm7 Courses, Git and GitHub basics, Practise: the lesson's 3 Git practice tasks (content/git/tasks), each opening in
// the same safe practice terminal at /me/practice/git/<id>. Solving at least 1 (saved to the account,
// lib/lessons/git/store.js) completes the lesson; the server checks the solve too.
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { IcArrowRight, IcCheckCircle, IcEdit } from '../../../../components/icons';
import { loadTask, taskPath } from '../../../../lib/lessons/git/bank';

const CHIP = { easy: 'mchip-ok', medium: 'mchip-warn', hard: 'mchip-bad' };

export default function GitPractise({ lesson, t, solved }) {
  const [list, setList] = useState(null);
  const done = new Set(solved || []);
  useEffect(() => {
    let on = true;
    Promise.all(lesson.practice.map((id) => loadTask(id).catch(() => null)))
      .then((ts) => on && setList(ts.map((x, k) => x || { id: lesson.practice[k], title: lesson.practice[k] })));
    return () => { on = false; };
  }, [lesson]);
  return (
    <section className="mcard cx-practise" aria-labelledby="cx-pr-h">
      <h2 className="mcard-title" id="cx-pr-h">{t('cx.practise')}</h2>
      <p className="small muted">{t('gx.practiseSub')}</p>
      {!list ? <p className="muted" role="status">{t('cx.loadingProblems')}</p> : (
        <ul className="cx-problems">
          {list.map((p) => {
            const isSolved = done.has(p.id);
            return (
              <li key={p.id} className="cx-problem" data-solved={isSolved || undefined} data-testid={`cx-problem-${p.id}`}>
                {isSolved ? <IcCheckCircle size={18} label={t('cx.solved')} /> : <IcEdit size={18} />}
                <span className="cx-problem-t">{p.title}</span>
                {p.level && <span className={`mchip ${CHIP[p.level]}`}>{t(`gx.level.${p.level}`)}</span>}
                <Link className={`btn ${isSolved ? 'btn-outline' : 'btn-ink'}`} to={taskPath(p.id)} data-testid={`cx-solve-${p.id}`}>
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
