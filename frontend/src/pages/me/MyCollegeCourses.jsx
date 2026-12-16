// Courses from my college (PR L4): an nm7 course my college gave my group with a deadline, on Home (the plans area
// of the My readiness card, from GET /api/me/readiness `courses`; backend app/college/course_assign.py). Each shows
// the deadline, my lessons done, whether I am on pace (and how many lessons to aim for by today when I am behind) and
// the next chapter's opening day when the college opens chapters week by week. Shown only while I share with that
// college; nothing in the preview build. The course link is written out (not lib/lessons coursePath) so Home does
// not load every course's chapter list.
import { Link } from 'react-router-dom';
import { IcCalendar, IcLock } from '../../components/icons';
import { ccDate, ct } from '../org/collegeCourseStrings';
import '../../styles/college-courses.css';

/** One assigned course (pure). */
export function MyCourseCard({ c, lang = 'en' }) {
  const t = ct(lang);
  const pr = c.progress || {};
  const pct = Math.max(0, Math.min(100, pr.pct || 0));
  return (
    <div className="cc-mine" data-testid={`cc-mine-${c.id}`}>
      <span className="cc-mine-h">
        <strong className="small">{t('cc.my', { course: c.name, college: c.college })}</strong>
        <span className="xs muted row g4"><IcCalendar size={14} />{t('cc.myDue', { date: ccDate(c.deadline) })}</span>
      </span>
      <span className="cc-prog">
        <span className="cc-bar" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100} aria-label={c.name}><span style={{ width: `${pct}%` }} /></span>
        <span className="xs" data-testid="cc-mine-progress">{t('cc.myProgress', { n: pr.done || 0, of: pr.total || 0, pct })}</span>
      </span>
      <span className="xs" data-testid="cc-mine-pace">{pr.finished ? t('cc.myDone') : pr.behind ? t('cc.myBehind', { n: pr.expected }) : t('cc.myOnPace')}</span>
      {c.nextOpen && <span className="xs muted cc-lock" data-testid="cc-mine-next"><IcLock size={14} />{t('cc.myNext', { n: c.nextOpen.chapter, date: ccDate(c.nextOpen.date) })}</span>}
      {!pr.finished && <Link className="btn btn-outline btn-sm" to={`/me/courses/${encodeURIComponent(c.course)}`} data-testid="cc-mine-go">{t('cc.go')}</Link>}
    </div>
  );
}

/** My assigned courses (nothing when there are none). */
export default function MyCollegeCourses({ courses, lang = 'en' }) {
  if (!courses?.length) return null;
  return <div className="stack g8" data-testid="cc-mine">{courses.map((c) => <MyCourseCard key={c.id} c={c} lang={lang} />)}</div>;
}
