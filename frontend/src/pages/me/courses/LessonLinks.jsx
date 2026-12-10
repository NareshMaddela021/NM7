// nm7 Courses K3, D3, E3 and A3: the small pieces other pages use to link to lessons (lib/lessons/links.js decides
// which lessons; a lesson that isn't live is never linked). SQL, Coding practice and Placement aptitude topic pages: See
// how it works. SQL and coding problem pages: Review: <lesson> (suggested after 2 wrong Submits); a Placement aptitude
// question: Review: <lesson> (suggested after a wrong answer). MS Office MCQs (E3): Review: <Excel lesson> after Check
// answer. Daily practice: Today's lesson. Home: Start the SQL course, then Continue your course (SQL, DSA, Excel, web or
// Aptitude). Learning paths: the course tasks of an SQL, DSA or Excel step. Mock test report, the SQL Challenge and
// contests: lesson links. English only, like the practice pages.
import { Link } from 'react-router-dom';
import { IcArrowRight, IcBook, IcCheck, IcPlay } from '../../../components/icons';
import { SQL, continueCourse, courseTasks, isCourseStep, liveLessons, startCourse, topicLessons } from '../../../lib/lessons/links';
import { useCourseT } from '../../../lib/lessons/strings';
import { useLessons } from '../../../lib/lessons/store';
import '../../../styles/courses.css';

/** SQL, Coding practice or Placement aptitude topic page: "See how it works", the topic's lessons of the course (SQL,
 *  DSA for Coding practice, Aptitude for Placement aptitude): live ones linked, a count of those still to come. */
export function TopicLessons({ topic, course = SQL }) {
  const { done } = useLessons();
  const all = topicLessons(topic, course);
  const live = all.filter((l) => l.live);
  if (!live.length) return null;
  const soon = all.length - live.length;
  return (
    <section className="px-card cx-links" aria-labelledby="cx-h-how" data-testid="cx-topic-lessons">
      <span className="row g8 small muted"><IcPlay size={16} />5-minute animated lessons</span>
      <h3 className="px-card-title" id="cx-h-how">See how it works</h3>
      <ul className="cx-link-list">
        {live.map((l) => (
          <li key={l.id}>
            <Link to={l.to} data-testid={`cx-topic-lesson-${l.id}`}>{l.chapter}.{l.n} {l.title}</Link>
            {done?.[l.id] && <span className="px-solved"><IcCheck size={14} />Done</span>}
          </li>
        ))}
      </ul>
      {soon > 0 && <span className="xs muted" data-testid="cx-topic-soon">{soon} more {soon === 1 ? 'lesson' : 'lessons'} on this topic coming soon.</span>}
    </section>
  );
}

/** SQL or coding problem page: "Review: <lesson>"; after 2 wrong Submits (not solved) it is suggested in a note. Also an
 *  MS Office MCQ's Excel lesson after Check answer (E3, testid ap-review-link). */
export function ReviewLesson({ lesson, nudge, testid = 'sq-review-link' }) {
  if (!lesson) return null;
  if (nudge) {
    return (
      <p className="px-note small row g8 wrap" role="note" data-testid="sq-review-nudge">
        <span>Stuck? A 5-minute lesson shows the idea step by step.</span>
        <Link className="btn btn-outline btn-sm" to={lesson.to} data-testid="sq-review-link">Review: {lesson.title}</Link>
      </p>
    );
  }
  return <Link className="small row g4 cx-review" to={lesson.to} data-testid={testid}><IcBook size={14} />Review: {lesson.title}</Link>;
}

/** Daily practice: Today's lesson for a student in a course (the server picks it: GET /api/me/daily lesson). Shown only
 *  when that lesson is live here; an extra, not one of the 5 items. */
export function TodayLesson({ lesson }) {
  const [l] = lesson ? liveLessons([lesson.id]) : [];
  if (!l) return null;
  return (
    <section className="px-card" data-testid="dp-lesson">
      <span className="row g8 small muted"><IcPlay size={16} />Today’s lesson · 5 min</span>
      <strong className="px-card-title">{l.title}</strong>
      <span className="xs muted">The next lesson of your course. An extra: it is not one of today’s 5.</span>
      {lesson.done
        ? <span className="px-solved" data-testid="dp-lesson-done"><IcCheck size={14} />Done today</span>
        : <Link className="btn btn-signal px-go" to={l.to} style={{ alignSelf: 'flex-start' }} data-testid="dp-lesson-go">Watch the lesson<IcArrowRight size={16} /></Link>}
    </section>
  );
}

/** Home: "Continue your course" (nothing until a lesson is finished, or once every live lesson is done). */
export function ContinueCourseView({ done }) {
  const c = continueCourse(done);
  if (!c) return null;
  const pct = c.total ? Math.round((100 * c.done) / c.total) : 0;
  return (
    <section className="card stack g8" aria-label="Continue your course" data-testid="home-course">
      <strong>Continue your course</strong>
      <span className="small">{c.course.title}: {c.done} of {c.total} lessons done. Next: {c.lesson.title}.</span>
      <span className="px-bar" role="progressbar" aria-label={c.course.title} aria-valuenow={c.done} aria-valuemin={0} aria-valuemax={c.total}><span style={{ width: `${pct}%` }} /></span>
      <span className="row g8 wrap">
        <Link className="btn btn-signal btn-sm" style={{ minHeight: 44 }} to={c.lesson.to} data-testid="home-course-go">Continue<IcArrowRight size={16} /></Link>
        <Link className="btn btn-outline btn-sm" style={{ minHeight: 44 }} to={c.course.to}>All lessons</Link>
      </span>
    </section>
  );
}

/** Home before the first lesson: "Start the SQL course" with the first live lesson and a Start button (PR H). */
export function StartCourseView({ done }) {
  const t = useCourseT();
  const s = startCourse(done);
  if (!s) return null;
  return (
    <section className="card stack g8" aria-label={t('cx.homeStart')} data-testid="home-course-start">
      <strong>{t('cx.homeStart')}</strong>
      <span className="small">{t('cx.homeLesson', { n: s.lesson.n, title: s.lesson.title })}, {t('cx.minutes', { n: s.minutes })}</span>
      <span className="row g8 wrap">
        <Link className="btn btn-signal btn-sm" style={{ minHeight: 44 }} to={s.lesson.to} data-testid="home-course-start-go">{t('cx.start')}<IcArrowRight size={16} /></Link>
        <Link className="btn btn-outline btn-sm" style={{ minHeight: 44 }} to={s.course.to}>{t('cx.homeAll')}</Link>
      </span>
      {s.ai && <Link className="small px-course-link" to={s.ai.to} data-testid="home-course-start-ai">{t('ai.homeStart')}<IcArrowRight size={14} /></Link>}
    </section>
  );
}

/** Home's course card: Start before any lesson is done, Continue after, nothing once every live lesson is done. */
export function HomeCourseView({ done }) {
  return startCourse(done) ? <StartCourseView done={done} /> : <ContinueCourseView done={done} />;
}

export default function ContinueCourse() {
  const { done, loading } = useLessons();
  return loading ? null : <HomeCourseView done={done} />;
}

/** Learning paths: an SQL, DSA, Excel, web or AI step's course tasks, done from lesson progress (no proof needed: the
 *  lessons are on nm7). */
export function CourseTasks({ step }) {
  return isCourseStep(step) ? <CourseTaskList step={step} /> : null; // other steps never ask for lesson progress
}

function CourseTaskList({ step }) {
  const { done } = useLessons();
  const tasks = courseTasks(step, done);
  if (!tasks.length) return null;
  return (
    <div className="stack g8" data-testid={`lp-course-${step.id}`}>
      <strong className="small">Course tasks</strong>
      <ul className="lp-tasks">
        {tasks.map((t) => (
          <li key={t.id} className="row g8 wrap" data-testid={`lp-course-task-${t.id}`} data-done={t.finished || undefined}>
            {t.finished ? <IcCheck size={16} /> : <IcBook size={16} />}
            <span className="small" style={{ flex: 1, minWidth: 0 }}>{t.text}<span className="xs muted"> · {t.done} of {t.total} lessons</span></span>
            <Link className="btn btn-outline btn-sm" to={t.to}>{t.finished ? 'Review' : t.done ? 'Continue' : 'Start'}</Link>
          </li>
        ))}
      </ul>
    </div>
  );
}

/** A lesson link list for the mock report, the SQL Challenge and contests: "Watch: <lesson>" for each live lesson. */
export function LessonChips({ lessons, testid }) {
  if (!lessons?.length) return null;
  return (
    <span className="row g8 wrap" data-testid={testid}>
      {lessons.map((l) => <Link key={l.id} className="btn btn-ghost btn-sm" to={l.to} data-testid={`${testid}-${l.id}`}><IcPlay size={14} />Watch: {l.title}</Link>)}
    </span>
  );
}
