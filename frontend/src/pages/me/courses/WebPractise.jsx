// nm7 Courses, How the web works and APIs, Practise: the lesson's 3 API practice tasks (each opens the task page,
// /me/practice/api/<id>, on the same request tester; the server checks the request and saves the solve) and, where
// the lesson links them, existing Networking and security questions. Solving 1 task completes the lesson (the server
// checks the solve too, app/lessons/router.py).
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { IcArrowRight, IcCheckCircle, IcEdit, IcHelp } from '../../../components/icons';
import { MCQ_TOPIC, loadBank, loadMcqs } from '../../../lib/lessons/web/bank';

const LEVEL_CHIP = { easy: 'mchip-ok', medium: 'mchip-warn', hard: 'mchip-bad' };

export default function WebPractise({ lesson, t, solved }) {
  const [list, setList] = useState(null);
  const [mcqs, setMcqs] = useState([]);
  const done = new Set(solved || []);
  useEffect(() => {
    let on = true;
    loadBank().then((bank) => on && setList(lesson.practice.map((id) => bank.find((x) => x.id === id) || { id, title: id })), () => on && setList(lesson.practice.map((id) => ({ id, title: id }))));
    loadMcqs(lesson.mcqs).then((q) => on && setMcqs(q), () => {});
    return () => { on = false; };
  }, [lesson]);
  return (
    <section className="mcard cx-practise" aria-labelledby="cx-pr-h">
      <h2 className="mcard-title" id="cx-pr-h">{t('cx.practise')}</h2>
      <p className="small muted">{t('wx.practiseSub')}</p>
      {!list ? <p className="muted" role="status">{t('cx.loadingProblems')}</p> : (
        <ul className="cx-problems">
          {list.map((p) => {
            const isSolved = done.has(p.id);
            return (
              <li key={p.id} className="cx-problem" data-solved={isSolved || undefined} data-testid={`cx-problem-${p.id}`}>
                {isSolved ? <IcCheckCircle size={18} label={t('cx.solved')} /> : <IcEdit size={18} />}
                <span className="cx-problem-t">{p.title}</span>
                {p.level && <span className={`mchip ${LEVEL_CHIP[p.level]}`}>{t(`wx.level.${p.level}`)}</span>}
                <Link className={`btn ${isSolved ? 'btn-outline' : 'btn-ink'}`} to={`/me/practice/api/${p.id}?lesson=${lesson.id}`} data-testid={`cx-solve-${p.id}`}>
                  {isSolved ? t('cx.solved') : t('cx.solve')}<IcArrowRight size={14} />
                </Link>
              </li>
            );
          })}
        </ul>
      )}
      {mcqs.length > 0 && (
        <>
          <h3 className="dx-h">{t('wx.mcqs')}</h3>
          <ul className="wx-mcqs" data-testid="wx-mcqs">
            {mcqs.map((q) => (
              <li key={q.id}><Link to={`/me/practice/aptitude/${MCQ_TOPIC}?q=${q.id}`} data-testid={`wx-mcq-${q.id}`}><IcHelp size={16} /><span className="small">{q.text.replace(/\*\*/g, '')}</span></Link></li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}
