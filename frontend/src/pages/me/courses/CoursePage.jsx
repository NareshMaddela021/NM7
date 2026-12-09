// nm7 Courses, one course (/me/courses/:course): its chapters (collapsible; the one I am in is open), each lesson with
// a done tick, the current lesson marked "Up next", x of y per chapter, the chapter quiz row and the certificate row
// (K2 fills them: course.json chapter.quiz and course.certificate). Lessons not in the app yet say Coming soon.
import { Link, useParams } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { IcArrowLeft, IcArrowRight, IcCap, IcCheckCircle, IcLock, IcPlay, IcStar } from '../../../components/icons';
import { courseById, currentLesson, lessonPath, progressOf } from '../../../lib/lessons';
import { useLessons } from '../../../lib/lessons/store';
import { useCourseT } from '../../../lib/lessons/strings';
import { CourseProgress } from './CoursesHome';
import '../../../styles/courses.css';

export default function CoursePage() {
  const { course: id } = useParams();
  const t = useCourseT();
  const course = courseById(id);
  const { done } = useLessons();
  if (!course) {
    return (
      <div className="stack g12">
        <Link className="px-back" to="/me/courses"><IcArrowLeft size={16} />{t('cx.title')}</Link>
        <p className="mcard mcard-tight" role="alert">This course isn't here yet.</p>
      </div>
    );
  }
  const cur = currentLesson(course, done);
  const prog = progressOf(course.lessons, done);
  return (
    <div className="stack g20">
      <Link className="px-back" to="/me/courses"><IcArrowLeft size={16} />{t('cx.title')}</Link>
      <MeHead title={course.title} sub={course.line} />
      <section className="mcard cx-course-top">
        <CourseProgress done={prog.done} total={prog.total} t={t} />
        {cur && <Link className="btn btn-ink cx-self" to={lessonPath(course.id, cur.id)} data-testid="cx-continue">{prog.done ? t('cx.continue') : t('cx.start')}: {cur.title}<IcArrowRight size={16} /></Link>}
      </section>
      <div className="stack g12">
        {course.chapters.map((ch) => {
          const p = progressOf(ch.lessons, done);
          const here = ch.lessons.some((l) => l.id === cur?.id);
          return (
            <details key={ch.id} className="mcard cx-chapter" open={here || undefined} data-testid={`cx-ch-${ch.n}`}>
              <summary>
                <span className="cx-ch-n">{ch.n}</span>
                <span className="cx-ch-t"><strong>{ch.title}</strong><span className="xs muted" data-testid={`cx-ch-${ch.n}-count`}>{p.done} of {p.total}</span></span>
              </summary>
              <ol className="cx-lessons">
                {ch.lessons.map((l) => {
                  const isDone = !!done[l.id];
                  const isCur = l.id === cur?.id;
                  const inner = (
                    <>
                      <span className="cx-tick">{isDone ? <IcCheckCircle size={20} label="Done" /> : l.live ? <IcPlay size={16} /> : <IcLock size={16} />}</span>
                      <span className="cx-l-t">{ch.n}.{l.n} {l.title}</span>
                      {isCur && <span className="mchip mchip-accent">{t('cx.upNext')}</span>}
                      {!l.live && <span className="xs muted">{t('cx.soon')}</span>}
                    </>
                  );
                  return (
                    <li key={l.id} data-done={isDone || undefined} data-current={isCur || undefined}>
                      {l.live
                        ? <Link className="cx-lesson" to={lessonPath(course.id, l.id)} aria-current={isCur ? 'step' : undefined} data-testid={`cx-lesson-${l.id}`}>{inner}</Link>
                        : <span className="cx-lesson cx-off">{inner}</span>}
                    </li>
                  );
                })}
                <li>
                  <span className="cx-lesson cx-off" data-testid={`cx-quiz-${ch.n}`}><span className="cx-tick"><IcStar size={16} /></span><span className="cx-l-t">{t('cx.quiz')}</span><span className="xs muted">{t('cx.quizSoon')}</span></span>
                </li>
              </ol>
            </details>
          );
        })}
        <section className="mcard mcard-flat cx-cert" data-testid="cx-cert">
          <span className="row g8"><IcCap size={18} /><strong>{t('cx.cert')}</strong></span>
          <span className="small muted">{t('cx.certSoon')}</span>
        </section>
      </div>
    </div>
  );
}
