// nm7 Courses (PR L3), on the course page: the grand assignment row at the end of each chapter and the course exam
// card (only for a course with an exam). What exists and my results come from the server (lib/lessons/exam): the tasks
// themselves are never in the browser's files. The course page loads this file after it shows (loadCourseTests, then
// the rows), so it adds nothing to the course page's own JavaScript. Nothing shows in the preview build (no API).
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { IcArrowRight, IcCap, IcCheckCircle, IcClock, IcShare, IcTarget, IcTrophy } from '../../../components/icons';
import { certDate } from '../../../lib/lessons/quizLite';
import { examPath, grandPath, loadExams, loadGrandList, whenText } from '../../../lib/lessons/exam';
import { useExamT } from '../../../lib/lessons/exam/pageStrings';
import { LIVE } from '../../../services/http';

import { CertLink } from '../CourseCertCard';

/** The certificate row's exam words (a course with an exam), loaded with this chunk so the course page stays small:
 *  earned: passed with p% and the verify code; not yet: the pass mark to reach. */
export function ExamCert({ cert }) {
  const t = useExamT();
  if (!cert.earned) return <span className="small muted" data-testid="cx-cert-needs">{t('ex.certNeeds', { p: cert.passMark || 85 })}</span>;
  return <>{cert.code && <span className="small">{t('ex.certByExam', { p: cert.percent })}</span>}{cert.code && <CertLink code={cert.code} url={cert.verifyUrl} t={t} testid="cx-cert-verify" />}</>;
}

/** -> { grand: { chapter: { title, passed, tries } }, points, exam: summary | null } for one course. Never fails. */
export async function loadCourseTests(course) {
  if (!LIVE) return { grand: {}, points: 0, exam: null }; // the preview build has no API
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

// One load per course page visit: every chapter row and the exam card share it (a new visit, 5 s later, asks again,
// so a grand assignment or exam just taken shows).
const loads = new Map();
function useCourseTests(course) {
  const [tests, setTests] = useState(null);
  useEffect(() => {
    if (!course) return undefined;
    let on = true;
    const old = loads.get(course);
    const p = old && Date.now() - old.at < 5000 ? old.p : loadCourseTests(course);
    if (p !== old?.p) loads.set(course, { at: Date.now(), p });
    p.then((x) => { if (on) setTests(x); }, () => {});
    return () => { on = false; };
  }, [course]);
  return tests;
}

/** The course page loads every part from here through one lazy wrapper (so its own JavaScript stays small): part
 *  grand (the chapter's GrandRow), exam (ExamCard) or row (the course page's certificate row, CertRow). grand and exam load their data themselves. */
export function TestsPart({ part, course, chapter, cert, ...rest }) {
  const tests = useCourseTests(part === 'row' ? null : course);
  if (part === 'row') return <CertRow course={course} cert={cert} {...rest} />;
  if (!tests) return null;
  if (part === 'grand') return <GrandRow course={course} chapter={chapter} g={tests.grand[chapter.id]} points={tests.points} />;
  return <ExamCard course={course} exam={tests.exam} />;
}

/** The course page's certificate row (here so the course page's own JavaScript stays small): what is left to do, or
 *  the earned certificate with Share and the Job Profile note. */
export function CertRow({ course, t, prog, quiz, cert, onShare, loading }) {
  const earned = !!cert?.earned;
  return (
    <section className="mcard mcard-flat cx-cert" data-testid="cx-cert" data-earned={earned || undefined}>
      <span className="row g8"><IcCap size={18} /><strong>{t('cx.cert')}</strong></span>
      {earned
        ? (
          <div className="cx-cert-earned" data-testid="cx-cert-earned">
            <strong>{course.title}{cert.at ? `, ${certDate(cert.at)}` : ''}</strong>
            <span className="small">{t('cx.certEarned', { c: course.title })}</span>
            {cert.code && <ExamCert cert={cert} />}
            <span className="xs muted">{cert.showOnJobProfile ? t('cx.certOn') : t('cx.certProfile')}</span>
            <button type="button" className="btn btn-signal cx-self" onClick={onShare} data-testid="cx-cert-share"><IcShare size={16} />{t('cx.certShare')}</button>
          </div>
        )
        : loading ? <span className="small muted" data-testid="cx-cert-loading">{t('cx.loadingProgress')}</span>
        : cert?.rule === 'exam' ? <ExamCert cert={cert} />
        : <span className="small muted" data-testid="cx-cert-needs">{t('cx.certNeeds', { l: prog.total, q: quiz.total, ld: prog.done, qd: quiz.done })}</span>}
    </section>
  );
}
