// nm7 Courses (/me/courses): one card per course with its title, lessons, time, my progress bar and Continue. SQL,
// step by step first; then DSA, visually (Coming next), Python step by step and Excel for data analysts (Later, not
// clickable). Signed-in only (inside the dashboard), free for every student.
import { Link } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { IcArrowRight, IcClock, IcBook, IcLock } from '../../../components/icons';
import { COURSE_CARDS, coursePath, currentLesson, lessonPath, progressOf } from '../../../lib/lessons';
import { useLessons } from '../../../lib/lessons/store';
import { useCourseT } from '../../../lib/lessons/strings';
import '../../../styles/courses.css';

export function CourseProgress({ done, total, t }) {
  const pct = total ? Math.round((done / total) * 100) : 0;
  return (
    <div className="mbar-wrap">
      <div className="mbar-row"><span className="mbar-label">{t('cx.done', { d: done, n: total })}</span><span className="mbar-val">{pct}%</span></div>
      <span className="mbar" role="progressbar" aria-valuemin={0} aria-valuemax={total} aria-valuenow={done} aria-label="Lessons done"><span style={{ width: `${pct}%` }} /></span>
    </div>
  );
}

export default function CoursesHome() {
  const t = useCourseT();
  const { done } = useLessons();
  return (
    <div className="stack g20">
      <MeHead title={t('cx.title')} sub={t('cx.sub')} />
      <div className="cx-cards">
        {COURSE_CARDS.map((c) => {
          if (!c.course) {
            return (
              <section key={c.id} className="mcard mcard-flat cx-card cx-card-off" aria-label={c.title} data-testid={`cx-card-${c.id}`}>
                <div className="row g8 between"><h2 className="mcard-title">{c.title}</h2><span className={`mchip ${c.status === 'next' ? 'mchip-accent' : 'mchip-neutral'}`}>{c.status === 'next' ? t('cx.next') : t('cx.later')}</span></div>
                <p className="mcard-sub">{c.line}</p>
                <span className="xs muted row g4"><IcLock size={14} />{c.status === 'next' ? t('cx.soon') : t('cx.later')}</span>
              </section>
            );
          }
          const course = c.course;
          const prog = progressOf(course.lessons, done);
          const cur = currentLesson(course, done);
          const started = prog.done > 0;
          return (
            <section key={c.id} className="mcard mcard-accent cx-card" aria-label={course.title} data-testid={`cx-card-${c.id}`}>
              <div className="row g8 between"><h2 className="mcard-title">{course.title}</h2><span className="mchip mchip-ok">Free</span></div>
              <p className="mcard-sub">{c.line}</p>
              <div className="row g12 wrap small muted">
                <span className="row g4"><IcBook size={16} />{t('cx.lessons', { n: course.total })}, {t('cx.chapters', { n: course.chapters.length })}</span>
                <span className="row g4"><IcClock size={16} />{t('cx.hours', { n: Math.round(course.minutes / 60) })}</span>
              </div>
              <CourseProgress done={prog.done} total={prog.total} t={t} />
              <div className="row g8 wrap">
                {cur
                  ? <Link className="btn btn-ink" to={lessonPath(course.id, cur.id)} data-testid="cx-continue">{started ? t('cx.continue') : t('cx.start')}: {cur.title}<IcArrowRight size={16} /></Link>
                  : null}
                <Link className="btn btn-outline" to={coursePath(course.id)} data-testid="cx-open-course">All lessons</Link>
              </div>
            </section>
          );
        })}
      </div>
    </div>
  );
}
