// nm7 Courses for colleges (PR L4): a lesson in a chapter my college has not opened yet (week-by-week unlock, only
// for the students of that assignment) shows "Chapter N opens on <date>" and a way back to the course, instead of
// the lesson. A lock never takes progress away: a lesson I already finished always opens. Without a lock (most
// students, the preview build, or when my courses could not be read) the lesson shows as before.
import { Link } from 'react-router-dom';
import { IcArrowLeft, IcLock } from '../../../components/icons';
import { coursePath } from '../../../lib/lessons';
import { chapterOpensOn, useCourseLocks } from '../../../lib/lessons/locks';
import { useLessons } from '../../../lib/lessons/store';
import { ccDate, ct } from '../../org/collegeCourseStrings';
import '../../../styles/college-courses.css';

/** The lock note (pure). */
export function LockNote({ course, chapter, opens, lang = 'en' }) {
  const t = ct(lang);
  return (
    <section className="mcard cc-lock-note" role="status" data-testid="cx-chapter-locked">
      <strong className="cc-lock"><IcLock size={18} />{t('cc.locked', { n: chapter, date: ccDate(opens) })}</strong>
      <span className="small muted">{t('cc.lockedHelp')}</span>
      <Link className="btn btn-outline btn-sm" to={coursePath(course.id)} data-testid="cx-locked-back"><IcArrowLeft size={16} />{t('cc.lockedBack')}</Link>
    </section>
  );
}

function Check({ course, lesson, opens, children }) {
  const { done, loading } = useLessons();
  if (loading) return null;
  return done?.[lesson.id] ? children : <LockNote course={course} chapter={lesson.chapter} opens={opens} />;
}

export default function ChapterGate({ course, lesson, children }) {
  const locks = useCourseLocks();
  if (!locks) return null; // read with the lesson file, so this is rarely seen
  const opens = chapterOpensOn(locks, course.id, lesson.chapter);
  if (!opens) return children;
  return <Check course={course} lesson={lesson} opens={opens}>{children}</Check>;
}
