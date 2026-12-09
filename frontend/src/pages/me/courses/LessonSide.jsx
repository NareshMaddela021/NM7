// nm7 Courses, the lesson page's right column (below the lesson on phones): Your progress (the steps of this lesson
// done, and the course's lessons done of its planned total with a bar), the chapter's lessons (the one on screen
// highlighted, done ticks, the chapter quiz row) and Key points (the lesson file's 2 to 4 keyPoints). A lesson that
// links to another course's lessons (SQL lesson 1 to What happens when you type a URL, W3) lists the live ones last.
import { Link } from 'react-router-dom';
import { IcBook, IcCheckCircle, IcLock, IcPlay, IcStar } from '../../../components/icons';
import { chapterOf, coursePath, lessonPath, progressOf } from '../../../lib/lessons';
import { relatedLessons } from '../../../lib/lessons/links';

/** The chapter quiz row: opens on the course page when the chapter has a quiz (K2), else Coming soon. */
function QuizRow({ course, ch, t, quiz }) {
  const passed = !!quiz?.passed;
  const inner = (
    <>
      <span className="cx-tick">{passed ? <IcCheckCircle size={18} label={t('cx.doneMark')} /> : <IcStar size={16} />}</span>
      <span className="cx-l-t">{t('cx.quiz')}</span>
      {!ch.quiz && <span className="xs muted">{t('cx.soon')}</span>}
    </>
  );
  return (
    <li data-done={passed || undefined}>
      {ch.quiz
        ? <Link className="cx-lesson" to={coursePath(course.id)} data-testid="cx-side-quiz">{inner}</Link>
        : <span className="cx-lesson cx-off" data-testid="cx-side-quiz">{inner}</span>}
    </li>
  );
}

/** Lessons of another course this lesson links to (only live ones; nothing when there are none). */
function Related({ id, t }) {
  const list = relatedLessons(id);
  if (!list.length) return null;
  return (
    <section className="mcard cx-side-card" data-testid="cx-related">
      <h2 className="mcard-title">{t('wx.related')}</h2>
      <ul className="stack g4" style={{ margin: 0, paddingLeft: 0, listStyle: 'none' }}>
        {list.map((l) => <li key={l.id}><Link className="small row g4" to={l.to} data-testid={`cx-related-${l.id}`}><IcBook size={14} />{l.title}</Link></li>)}
      </ul>
    </section>
  );
}

export default function LessonSide({ course, lesson, done, stepsDone, stepsTotal, quizzes, t }) {
  const ch = chapterOf(course, lesson.chapter);
  const prog = progressOf(course.lessons, done);
  const pct = prog.total ? Math.round((prog.done / prog.total) * 100) : 0;
  return (
    <aside className="cx-side" aria-label={t('cx.yourProgress')}>
      <section className="mcard cx-side-card" data-testid="cx-progress">
        <h2 className="mcard-title">{t('cx.yourProgress')}</h2>
        <p className="small cx-side-steps" data-testid="cx-steps-done">{t('cx.stepsDone', { d: stepsDone, n: stepsTotal })}</p>
        <div className="mbar-wrap">
          <div className="mbar-row"><span className="mbar-label">{course.title}</span><span className="mbar-val" data-testid="cx-course-done">{t('cx.courseLessons', { d: prog.done, n: prog.total })}</span></div>
          <span className="mbar" role="progressbar" aria-valuemin={0} aria-valuemax={prog.total} aria-valuenow={prog.done} aria-label={course.title}><span style={{ width: `${pct}%` }} /></span>
        </div>
        {ch && (
          <div className="stack g8">
            <h3 className="cx-side-h">{t('cx.inChapter', { n: ch.n, t: ch.title })}</h3>
            <ol className="cx-lessons cx-side-lessons" data-testid="cx-side-lessons">
              {ch.lessons.map((l) => {
                const isDone = !!done?.[l.id];
                const here = l.id === lesson.id;
                const inner = (
                  <>
                    <span className="cx-tick">{isDone ? <IcCheckCircle size={18} label={t('cx.doneMark')} /> : l.live ? <IcPlay size={14} /> : <IcLock size={14} />}</span>
                    <span className="cx-l-t">{ch.n}.{l.n} {l.title}</span>
                  </>
                );
                return (
                  <li key={l.id} data-done={isDone || undefined} data-current={here || undefined}>
                    {l.live && !here
                      ? <Link className="cx-lesson" to={lessonPath(course.id, l.id)} data-testid={`cx-side-${l.id}`}>{inner}</Link>
                      : <span className={`cx-lesson${l.live ? '' : ' cx-off'}`} aria-current={here ? 'page' : undefined} data-testid={`cx-side-${l.id}`}>{inner}</span>}
                  </li>
                );
              })}
              <QuizRow course={course} ch={ch} t={t} quiz={ch.quiz ? quizzes?.[ch.quiz] : null} />
            </ol>
          </div>
        )}
      </section>
      {lesson.keyPoints?.length > 0 && (
        <section className="mcard cx-side-card cx-keys" data-testid="cx-keypoints">
          <h2 className="mcard-title">{t('cx.keyPoints')}</h2>
          <ul>{lesson.keyPoints.map((k) => <li key={k}>{k}</li>)}</ul>
        </section>
      )}
      <Related id={lesson.id} t={t} />
    </aside>
  );
}
