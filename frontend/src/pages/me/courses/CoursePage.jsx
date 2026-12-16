// nm7 Courses, one course (/me/courses/:course): its chapters (collapsible; the one I am in is open), each lesson with
// a done tick, the current lesson marked "Up next", x of y per chapter, the chapter quiz row and the certificate row
// (course.json chapter.quiz opens the quiz dialog, Quiz.jsx; the certificate row shows what is left, or the earned
// certificate with Share: a course share card through ShareCardSheet, kind "course"). Lessons not in the app yet say
// Coming soon. DSA, visually suggests Programming basics first to a student with no coding solves yet (a note with a
// link, never a lock: the course opens anyway).
// PR L3: each chapter ends with its grand assignment row (when it has one) and a course with an exam shows the exam card
// before the certificate row; its certificate is earned by the exam and shows the verify code (CourseTests.jsx).
// Until my progress arrives (lib/lessons/store useLessons loading) the bar, Continue, the chapter counts and the
// certificate row show as skeletons: never "0 of 60" and Start before the real "1 of 60" and Continue.
import { Suspense, lazy, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { IcArrowLeft, IcArrowRight, IcCap, IcCheckCircle, IcLock, IcPlay, IcShare, IcStar } from '../../../components/icons';
import { courseById, currentLesson, lessonPath, progressOf } from '../../../lib/lessons';
import { useLessons } from '../../../lib/lessons/store';
import { useCoding } from '../../../lib/codingStore';
import { useCourseT } from '../../../lib/lessons/strings';
import { POINTS_PER_QUIZ, certDate, hasQuiz, quizProgress } from '../../../lib/lessons/quiz';
import { ContinueSkeleton, CourseProgress } from './CoursesHome';
import { LIVE } from '../../../services/http';
import '../../../styles/courses.css';

const BASICS_BASE = '/me/practice/basics'; // lib/basics BASICS_BASE (not imported: it brings the basics topics)
const Quiz = lazy(() => import('./Quiz'));
const ShareCardSheet = lazy(() => import('../../../components/ShareCardSheet'));
// PR L3, loaded after the page shows: the grand assignment rows, the course exam card and the verify code
const GrandRow = lazy(() => import('./CourseTests').then((m) => ({ default: m.GrandRow })));
const ExamCard = lazy(() => import('./CourseTests').then((m) => ({ default: m.ExamCard })));
const CertLink = lazy(() => import('../CourseCertCard').then((m) => ({ default: m.CertLink })));
const NO_TESTS = { grand: {}, points: 0, exam: null };

export default function CoursePage() {
  const { course: id } = useParams();
  const t = useCourseT();
  const course = courseById(id);
  const { done, quizzes: quizzesIn, certificates, reload, loading } = useLessons();
  const [quizOpen, setQuizOpen] = useState(null); // the chapter whose quiz is open
  const [share, setShare] = useState(false);
  const [taken, setTaken] = useState(null); // { quizzes, certificates } from a quiz just taken
  const myQuizzes = taken?.quizzes || quizzesIn || {};
  const coding = useCoding();
  const [tests, setTests] = useState(NO_TESTS); // PR L3: grand assignments and the course exam (CourseTests.jsx)
  useEffect(() => {
    if (!LIVE) return undefined;
    let on = true;
    import('./CourseTests').then((m) => m.loadCourseTests(id)).then((x) => { if (on) setTests(x); }, () => {});
    return () => { on = false; };
  }, [id]);
  if (!course) {
    return (
      <div className="stack g12">
        <Link className="px-back" to="/me/courses"><IcArrowLeft size={16} />{t('cx.title')}</Link>
        <p className="mcard mcard-tight" role="alert">This course isn't here yet.</p>
      </div>
    );
  }
  const cert = (taken?.certificates?.[course.id] ? { ...certificates?.[course.id], ...taken.certificates[course.id] } : certificates?.[course.id]) || null;
  const cur = currentLesson(course, done);
  const prog = progressOf(course.lessons, done);
  return (
    <div className="stack g20">
      <Link className="px-back" to="/me/courses"><IcArrowLeft size={16} />{t('cx.title')}</Link>
      <MeHead title={course.title} sub={course.line} />
      <section className="mcard cx-course-top">
        <CourseProgress done={prog.done} total={prog.total} t={t} loading={loading} />
        {loading ? <ContinueSkeleton className="cx-self" /> : cur && <Link className="btn btn-ink cx-self" to={lessonPath(course.id, cur.id)} data-testid="cx-continue">{prog.done ? t('cx.continue') : t('cx.start')}: {cur.title}<IcArrowRight size={16} /></Link>}
      </section>
      {course.id === 'dsa' && !coding.loading && !coding.error && !coding.solved?.length && (
        <p className="px-note small row g8 wrap" role="note" data-testid="cx-basics-first">
          <span>{t('cx.basicsFirst')}</span>
          <Link className="btn btn-outline btn-sm" to={BASICS_BASE} data-testid="cx-basics-go">{t('cx.basicsGo')}</Link>
        </p>
      )}
      <div className="stack g12">
        {course.chapters.map((ch) => {
          const p = progressOf(ch.lessons, done);
          const here = !loading && ch.lessons.some((l) => l.id === cur?.id);
          return (
            <details key={ch.id} className="mcard cx-chapter" open={here || undefined} data-testid={`cx-ch-${ch.n}`}>
              <summary>
                <span className="cx-ch-n">{ch.n}</span>
                <span className="cx-ch-t"><strong>{ch.title}</strong><span className="xs muted" data-testid={`cx-ch-${ch.n}-count`}>{loading ? t('cx.lessons', { n: p.total }) : `${p.done} of ${p.total}`}</span></span>
              </summary>
              <ol className="cx-lessons">
                {ch.lessons.map((l) => {
                  const isDone = !!done[l.id];
                  const isCur = !loading && l.id === cur?.id;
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
                <li data-passed={myQuizzes[ch.quiz]?.passed || undefined}>
                  {hasQuiz(course.id, ch.quiz)
                    ? (
                      <button type="button" className="cx-lesson" onClick={() => setQuizOpen(ch)} data-testid={`cx-quiz-${ch.n}`}>
                        <span className="cx-tick">{myQuizzes[ch.quiz]?.passed ? <IcCheckCircle size={20} label="Passed" /> : <IcStar size={16} />}</span>
                        <span className="cx-l-t">{t('cx.quiz')}</span>
                        <span className="xs muted">{myQuizzes[ch.quiz]?.passed ? t('cx.quizPassed', { b: myQuizzes[ch.quiz].best }) : myQuizzes[ch.quiz]?.tries ? t('cx.quizTried', { b: myQuizzes[ch.quiz].best }) : t('cx.quizOpen', { n: POINTS_PER_QUIZ })}</span>
                      </button>
                    )
                    : <span className="cx-lesson cx-off" data-testid={`cx-quiz-${ch.n}`}><span className="cx-tick"><IcStar size={16} /></span><span className="cx-l-t">{t('cx.quiz')}</span><span className="xs muted">{t('cx.quizSoon')}</span></span>}
                </li>
                {tests.grand[ch.id] && <Suspense fallback={null}><GrandRow course={course.id} chapter={ch} g={tests.grand[ch.id]} points={tests.points} /></Suspense>}
              </ol>
            </details>
          );
        })}
        {tests.exam && <Suspense fallback={null}><ExamCard course={course.id} exam={tests.exam} /></Suspense>}
        <CertRow course={course} t={t} prog={prog} quiz={quizProgress(course, myQuizzes)} cert={cert} onShare={() => setShare(true)} loading={loading} />
      </div>
      {quizOpen && (
        <Suspense fallback={null}>
          <Quiz course={course.id} quizId={quizOpen.quiz} title={`${t('cx.quiz')} ${quizOpen.n}: ${quizOpen.title}`} t={t} onClose={() => { setQuizOpen(null); reload?.(); }} onDone={(r) => r?.quizzes && setTaken({ quizzes: r.quizzes, certificates: r.certificates })} />
        </Suspense>
      )}
      {share && <Suspense fallback={null}><ShareCardSheet what={{ kind: 'course', item: course.id }} onClose={() => setShare(false)} /></Suspense>}
    </div>
  );
}

/** The certificate row: what is left to do, or the earned certificate with Share and the Job Profile note. */
function CertRow({ course, t, prog, quiz, cert, onShare, loading }) {
  const earned = !!cert?.earned;
  return (
    <section className="mcard mcard-flat cx-cert" data-testid="cx-cert" data-earned={earned || undefined}>
      <span className="row g8"><IcCap size={18} /><strong>{t('cx.cert')}</strong></span>
      {earned
        ? (
          <div className="cx-cert-earned" data-testid="cx-cert-earned">
            <strong>{course.title}{cert.at ? `, ${certDate(cert.at)}` : ''}</strong>
            <span className="small">{t('cx.certEarned', { c: course.title })}</span>
            {cert.code && <span className="small">{t('ex.certByExam', { p: cert.percent })}</span>}
            {cert.code && <Suspense fallback={null}><CertLink code={cert.code} url={cert.verifyUrl} testid="cx-cert-verify" /></Suspense>}
            <span className="xs muted">{cert.showOnJobProfile ? t('cx.certOn') : t('cx.certProfile')}</span>
            <button type="button" className="btn btn-signal cx-self" onClick={onShare} data-testid="cx-cert-share"><IcShare size={16} />{t('cx.certShare')}</button>
          </div>
        )
        : loading ? <span className="small muted" data-testid="cx-cert-loading">{t('cx.loadingProgress')}</span>
        : cert?.rule === 'exam' ? <span className="small muted" data-testid="cx-cert-needs">{t('ex.certNeeds', { p: cert.passMark || 85 })}</span>
        : <span className="small muted" data-testid="cx-cert-needs">{t('cx.certNeeds', { l: prog.total, q: quiz.total, ld: prog.done, qd: quiz.done })}</span>}
    </section>
  );
}
