// nm7 Courses (PR L3), on the course page: the grand assignment row at the end of each chapter and the course exam
// card (only for a course with an exam). What exists and my results come from the server (lib/lessons/exam): the tasks
// themselves are never in the browser's files. The course page loads this file after it shows (loadCourseTests, then
// the rows), so it adds nothing to the course page's own JavaScript. Nothing shows in the preview build (no API).
import { Link } from 'react-router-dom';
import { IcArrowRight, IcCheckCircle, IcClock, IcTarget, IcTrophy } from '../../../components/icons';
import { examPath, grandPath, loadExams, loadGrandList, whenText } from '../../../lib/lessons/exam';
import { useExamT } from '../../../lib/lessons/exam/pageStrings';

/** -> { grand: { chapter: { title, passed, tries } }, points, exam: summary | null } for one course. Never fails. */
export async function loadCourseTests(course) {
  const [g, e] = await Promise.all([loadGrandList(course).catch(() => null), loadExams().catch(() => null)]);
  return { grand: g?.chapters || {}, points: g?.pointsPerTask || 0, exam: e?.exams?.[course] || null };
}

/** The chapter's grand assignment, as a row after its quiz. */
export function GrandRow({ course, chapter, g, points }) {
  const t = useExamT();
  if (!g) return null;
  return (
    <li data-passed={g.passed || undefined}>
      <Link className="cx-lesson" to={grandPath(course, chapter.id)} data-testid={`cx-grand-${chapter.n}`}>
        <span className="cx-tick">{g.passed ? <IcCheckCircle size={20} label={t('ex.grandPassed')} /> : <IcTarget size={16} />}</span>
        <span className="cx-l-t">{t('ex.grand')}: {g.title}</span>
        <span className="xs muted">{g.passed ? t('ex.grandPassed') : g.tries ? t('ex.grandTried', { n: g.tries }) : t('ex.grandOpen', { n: points })}</span>
      </Link>
    </li>
  );
}

/** The course exam card, before the certificate row. */
export function ExamCard({ course, exam }) {
  const t = useExamT();
  if (!exam) return null;
  const open = exam.why === 'open';
  return (
    <section className="mcard mcard-flat stack g8" data-testid="cx-exam">
      <span className="row g8"><IcTrophy size={18} /><strong>{t('ex.exam')}</strong>{exam.best != null && <span className="xs muted">{t('ex.best', { p: exam.best })}</span>}</span>
      <span className="small">{t('ex.cardLine', { m: exam.minutes, p: exam.passMark, l: exam.left, n: exam.tries })}</span>
      {exam.passed && <span className="small row g4"><IcCheckCircle size={16} />{t('ex.passedAlready')}</span>}
      {exam.why === 'wait' && <span className="small row g4"><IcClock size={16} />{t('ex.wait', { d: whenText(exam.nextAt) })}</span>}
      <Link className={`btn ${open || exam.canStart ? 'btn-signal' : 'btn-outline'} btn-sm`} style={{ alignSelf: 'flex-start' }} to={examPath(course)} data-testid="cx-exam-open">
        {open ? t('ex.cardResume') : t('ex.cardOpen')}<IcArrowRight size={16} />
      </Link>
    </section>
  );
}
