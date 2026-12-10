// nm7 Courses, Practise: the lesson's 3 existing nm7 problems, each with Solve, which opens the normal problem page:
// SQL problems (content/sql/problems) for the SQL course, Coding practice problems from the matching topic
// (content/coding/problems) for DSA, visually, Placement aptitude questions (content/aptitude, opened on the topic page
// at that question) for Aptitude, visually, with the same pages and points as practice; API practice tasks for How
// the web works and APIs (WebPractise.jsx). Solving at least 1
// completes the lesson (LessonPage.jsx shows the completion box; the server checks the solve too). All inside nm7.
// Excel for data analysts: 3 Excel practice tasks (content/excel/tasks, the live-sheet task page /me/practice/excel/<id>).
// AI basics for everyone: 3 Placement aptitude AI literacy questions (content/aptitude/questions/ai-literacy.json), opened
// like Aptitude, visually's; a right answer there counts as solved.
// Git and GitHub basics: 3 Git practice tasks (content/git/tasks), each in the safe practice terminal (git/GitPractise.jsx).
// AI basics for everyone, chapter "Prompting well": a link to Practice, Prompt challenges under the Practise list.
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { IcArrowRight, IcCheckCircle, IcEdit } from '../../../components/icons';
import { LEVEL_NAME } from '../../../lib/codingLite';
import { loadProblem } from '../../../lib/sql';
import { loadTopic, topicOfId } from '../../../lib/aptitude';
import { loadTask, taskPath } from '../../../lib/excel/tasks';
import WebPractise from './WebPractise';
import GitPractise from './git/GitPractise';
import { practiseLink } from '../../../lib/promptChallenges/links';

/** A Placement aptitude question as a Practise row: its first words as the title, opened at that question. */
const aptRow = async (id) => {
  const q = (await loadTopic(topicOfId(id))).find((x) => x.id === id);
  if (!q) return null;
  const words = q.text.replace(/\*\*/g, '').split(/\s+/);
  return { id, level: q.level, title: words.length > 14 ? `${words.slice(0, 14).join(' ')}...` : words.join(' ') };
};
const SUB = { dsa: 'dx.practiseSub', excel: 'xl.practiseSub', aptitude: 'ax.practiseSub', ai: 'ai.practiseSub' };
const APT_COURSES = ['aptitude', 'ai']; // their Practise items are Placement aptitude questions
const linkTo = (course, id) => {
  if (APT_COURSES.includes(course)) return `/me/practice/aptitude/${topicOfId(id)}?q=${id}`;
  if (course === 'excel') return taskPath(id);
  return `/me/practice/${course === 'dsa' ? 'coding' : 'sql'}/${id}`;
};

export default function Practise(props) {
  if (props.lesson.course === 'git') return <GitPractise {...props} />;
  const main = props.lesson.course === 'web' ? <WebPractise {...props} /> : <ProblemPractise {...props} />;
  const extra = practiseLink(props.lesson); // AI basics, "Prompting well": also Prompt challenges
  return extra ? <>{main}<PromptChallengesLink link={extra} /></> : main;
}

/** The AI basics course's Prompting chapter: a way on to Practice, Prompt challenges (lib/promptChallenges/links.js). */
export function PromptChallengesLink({ link }) {
  return (
    <section className="mcard mcard-tight" data-testid="cx-prompt-challenges">
      <strong>{link.text}</strong>
      <span className="small muted">{link.line}</span>
      <Link className="btn btn-outline" to={link.to} style={{ alignSelf: 'flex-start' }} data-testid="cx-prompt-challenges-link">Open Prompt challenges<IcArrowRight size={14} /></Link>
    </section>
  );
}

function ProblemPractise({ lesson, t, solved }) {
  const [list, setList] = useState(null);
  const done = new Set(solved || []);
  const coding = lesson.course === 'dsa';
  const excel = lesson.course === 'excel';
  useEffect(() => {
    let on = true;
    const load = APT_COURSES.includes(lesson.course)
      ? (id) => aptRow(id).catch(() => null)
      : coding
        ? (id) => import('../../../lib/coding').then((m) => m.problemById(id)).catch(() => null) // the coding problems (several MB) load only here
        : excel ? (id) => loadTask(id).catch(() => null) : (id) => loadProblem(id).catch(() => null);
    Promise.all(lesson.practice.map(load))
      .then((ps) => on && setList(ps.map((x, k) => x || { id: lesson.practice[k], title: lesson.practice[k] })));
    return () => { on = false; };
  }, [lesson, coding, excel]);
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
