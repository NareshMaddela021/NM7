// nm7 Courses, one course (/me/courses/:course): its chapters (collapsible; the one I am in is open), each lesson with
// a done tick, the current lesson marked "Up next", x of y per chapter, the chapter quiz row and the certificate row
// (course.json chapter.quiz opens the quiz dialog, Quiz.jsx; the certificate row shows what is left, or the earned
// certificate with Share: a course share card through ShareCardSheet, kind "course"). Lessons not in the app yet say
// Coming soon. DSA, visually suggests Programming basics first to a student with no coding solves yet (a note with a
// link, never a lock: the course opens anyway). A chapter with a topic intro (PR L6-SQL) lists it first.
// PR L3: each chapter ends with its grand assignment row (when it has one) and a course with an exam shows the exam card
// before the certificate row; its certificate is earned by the exam and shows the verify code (CourseTests.jsx).
// Until my progress arrives (lib/lessons/store useLessons loading) the bar, Continue, the chapter counts and the
// certificate row show as skeletons: never "0 of 60" and Start before the real "1 of 60" and Continue.
// PR L4: a college that gave this course with chapters opening week by week locks the chapters not open yet for its
// students only: "Chapter N opens on <date>" (lib/lessons/locks). Lessons already finished stay open.
// PR L2: under the progress, About this course, What you'll learn, total hours and This course includes; each live
// lesson shows its 6 step dots (Watch only with a video) and the page ends with Download all cheat sheets, one PDF per
// chapter (CourseOverview.jsx, lib/lessons/overview.js). The bar's % is lessons complete; x of y lesson steps sits under it.
import { Suspense, lazy, useEffect, useState } from 'react';
import { lazyRetry } from '../../../lib/chunks';
import { Link, useParams } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { IcArrowLeft, IcArrowRight, IcBook, IcCheckCircle, IcLock, IcPlay, IcStar } from '../../../components/icons';
import { courseById, currentLesson, lessonPath, progressOf } from '../../../lib/lessons';
import { useLessons } from '../../../lib/lessons/store';
import { TOPIC_COURSES } from '../../../lib/lessons/extras/topicCourses';
import { useCoding } from '../../../lib/codingStore';
import { useCourseT } from '../../../lib/lessons/strings';
import { POINTS_PER_QUIZ, quizListed, quizProgress } from '../../../lib/lessons/quizLite'; // not quiz.js: its file map loads with the quiz
import { ContinueSkeleton, CourseProgress } from './CoursesHome';
import '../../../styles/courses.css';
import '../../../styles/college-courses.css';

const BASICS_BASE = '/me/practice/basics'; // lib/basics BASICS_BASE (not imported: it brings the basics topics)
const Quiz = lazy(() => import('./Quiz'));
const ShareCardSheet = lazy(() => import('../../../components/ShareCardSheet'));
// PR L3, loaded after the page shows: the grand assignment rows, the course exam card and the verify code
const courseTests = () => import('./CourseTests');
const Tests = lazy(() => courseTests().then((m) => ({ default: m.TestsPart }))); // part: grand | exam | cert
// PR L2: the overview (About, What you'll learn, hours, This course includes, step dots, cheat sheets) is its own chunk
const overview = () => import('./CourseOverview');
const part = (name) => lazy(lazyRetry(() => overview().then((m) => ({ default: m[name] }))));
const CourseAbout = part('CourseAbout');
const StepDots = part('StepDots');
const StepCount = part('StepCount');
const DotsKey = part('DotsKey');
const CheatSheets = part('CheatSheets');

export default function CoursePage() {
  const { course: id } = useParams();
  const t = useCourseT();
  const course = courseById(id);
  const { done, quizzes: quizzesIn, certificates, reload, loading, steps } = useLessons();
  const [quizOpen, setQuizOpen] = useState(null); // the chapter whose quiz is open
  const [share, setShare] = useState(false);
  const [taken, setTaken] = useState(null); // { quizzes, certificates } from a quiz just taken
  const myQuizzes = taken?.quizzes || quizzesIn || {};
  const coding = useCoding();
  const [lk, setLk] = useState(null); // { locks, m }: the lock code loads after the page shows, so the page stays small
  useEffect(() => {
    let on = true;
    import('../../../lib/lessons/locks').then((m) => m.loadMyCourses().then((r) => { if (on) setLk({ locks: r.locks, m }); }));
    return () => { on = false; };
  }, []);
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
        <div className="stack g4">
          <CourseProgress done={prog.done} total={prog.total} t={t} loading={loading} />
          {!loading && <Suspense fallback={null}><StepCount course={course} steps={steps} done={done} t={t} /></Suspense>}
        </div>
        {loading ? <ContinueSkeleton className="cx-self" /> : cur && <Link className="btn btn-ink cx-self" to={lessonPath(course.id, cur.id)} data-testid="cx-continue">{prog.done ? t('cx.continue') : t('cx.start')}: {cur.title}<IcArrowRight size={16} /></Link>}
      </section>
      <Suspense fallback={<div className="mcard co-about-wait" aria-busy="true" data-testid="co-about-loading" />}><CourseAbout course={course} t={t} /></Suspense>
      {course.id === 'dsa' && !coding.loading && !coding.error && !coding.solved?.length && (
        <p className="px-note small row g8 wrap" role="note" data-testid="cx-basics-first">
          <span>{t('cx.basicsFirst')}</span>
          <Link className="btn btn-outline btn-sm" to={BASICS_BASE} data-testid="cx-basics-go">{t('cx.basicsGo')}</Link>
        </p>
      )}
      <div className="stack g12">
        <Suspense fallback={null}><DotsKey t={t} /></Suspense>
        {course.chapters.map((ch) => {
          const p = progressOf(ch.lessons, done);
          const here = !loading && ch.lessons.some((l) => l.id === cur?.id);
          const opens = lk ? lk.m.chapterOpensOn(lk.locks, course.id, ch.n) : '';
          return (
            <details key={ch.id} className="mcard cx-chapter" open={here || undefined} data-testid={`cx-ch-${ch.n}`}>
              <summary>
                <span className="cx-ch-n">{ch.n}</span>
                <span className="cx-ch-t"><strong>{ch.title}</strong><span className="xs muted" data-testid={`cx-ch-${ch.n}-count`}>{loading ? t('cx.lessons', { n: p.total }) : `${p.done} of ${p.total}`}</span>{opens && <span className="xs cc-lock" data-testid={`cx-ch-${ch.n}-opens`}><IcLock size={14} />{lk.m.opensText(ch.n, opens)}</span>}</span>
              </summary>
              <ol className="cx-lessons">
                {TOPIC_COURSES.has(course.id) && ch.lessons[0] && <TopicRow course={course} ch={ch} read={!!done[ch.lessons[0].id]} t={t} />}
                {ch.lessons.map((l) => {
                  const isDone = !!done[l.id];
                  const isCur = !loading && l.id === cur?.id;
                  const shut = l.live && opens && lk.m.lockedOn(lk.locks, course.id, ch.n, l.id, done); // never a lesson already done
                  const inner = (
                    <>
                      <span className="cx-tick">{isDone ? <IcCheckCircle size={20} label="Done" /> : l.live ? <IcPlay size={16} /> : <IcLock size={16} />}</span>
                      <span className="cx-l-t">{ch.n}.{l.n} {l.title}</span>
                      {isCur && <span className="mchip mchip-accent">{t('cx.upNext')}</span>}
                      {l.live && !loading && <Suspense fallback={null}><StepDots course={course} lesson={l} saved={steps?.[l.id]} complete={isDone} t={t} /></Suspense>}
                      {!l.live && <span className="xs muted">{t('cx.soon')}</span>}
                    </>
                  );
                  return (
                    <li key={l.id} data-done={isDone || undefined} data-current={isCur || undefined}>
                      {shut
                        ? <span className="cx-lesson cx-off cc-locked" data-testid={`cx-locked-${l.id}`}><span className="cx-tick"><IcLock size={16} /></span><span className="cx-l-t">{ch.n}.{l.n} {l.title}</span></span>
                        : l.live
                        ? <Link className="cx-lesson" to={lessonPath(course.id, l.id)} aria-current={isCur ? 'step' : undefined} data-testid={`cx-lesson-${l.id}`}>{inner}</Link>
                        : <span className="cx-lesson cx-off">{inner}</span>}
                    </li>
                  );
                })}
                <li data-passed={myQuizzes[ch.quiz]?.passed || undefined}>
                  {quizListed(course.id, ch.quiz)
                    ? (
                      <button type="button" className="cx-lesson" onClick={() => setQuizOpen(ch)} data-testid={`cx-quiz-${ch.n}`}>
                        <span className="cx-tick">{myQuizzes[ch.quiz]?.passed ? <IcCheckCircle size={20} label="Passed" /> : <IcStar size={16} />}</span>
                        <span className="cx-l-t">{t('cx.quiz')}</span>
                        <span className="xs muted">{myQuizzes[ch.quiz]?.passed ? t('cx.quizPassed', { b: myQuizzes[ch.quiz].best }) : myQuizzes[ch.quiz]?.tries ? t('cx.quizTried', { b: myQuizzes[ch.quiz].best }) : t('cx.quizOpen', { n: POINTS_PER_QUIZ })}</span>
                      </button>
                    )
                    : <span className="cx-lesson cx-off" data-testid={`cx-quiz-${ch.n}`}><span className="cx-tick"><IcStar size={16} /></span><span className="cx-l-t">{t('cx.quiz')}</span><span className="xs muted">{t('cx.quizSoon')}</span></span>}
                </li>
                <Suspense fallback={null}><Tests part="grand" course={course.id} chapter={ch} /></Suspense>
              </ol>
            </details>
          );
        })}
        <Suspense fallback={null}><Tests part="exam" course={course.id} /></Suspense>
        {/* the certificate row loads with the exam parts, after the page shows; meanwhile the same "loading" line */}
        <Suspense fallback={<section className="mcard mcard-flat cx-cert" data-testid="cx-cert"><span className="small muted" data-testid="cx-cert-loading">{t('cx.loadingProgress')}</span></section>}>
          <Tests part="row" course={course} t={t} prog={prog} quiz={quizProgress(course, myQuizzes)} cert={cert} onShare={() => setShare(true)} loading={loading} />
        </Suspense>
      </div>
      <Suspense fallback={null}><CheatSheets course={course} t={t} /></Suspense>
      {quizOpen && (
        <Suspense fallback={null}>
          <Quiz course={course.id} quizId={quizOpen.quiz} title={`${t('cx.quiz')} ${quizOpen.n}: ${quizOpen.title}`} t={t} onClose={() => { setQuizOpen(null); reload?.(); }} onDone={(r) => r?.quizzes && setTaken({ quizzes: r.quizzes, certificates: r.certificates })} />
        </Suspense>
      )}
      {share && <Suspense fallback={null}><ShareCardSheet what={{ kind: 'course', item: course.id }} onClose={() => setShare(false)} /></Suspense>}
    </div>
  );
}

/** PR L6-SQL: the chapter's topic intro, first in the chapter (read before its first lesson; it is a step of that
 *  lesson). Ticked once that lesson is complete (the lesson page shows the Topic step itself ticked once read). */
function TopicRow({ course, ch, read, t }) {
  return (
    <li data-done={read || undefined}>
      <Link className="cx-lesson" to={`/me/courses/${course.id}/topic/${ch.id}`} data-testid={`cx-topic-${ch.n}`}>
        <span className="cx-tick">{read ? <IcCheckCircle size={20} label="Done" /> : <IcBook size={16} />}</span>
        <span className="cx-l-t">{t('ix.topicRow')}</span>
        <span className="xs muted">{t('ix.topicRowSub', { n: `${ch.n}.${ch.lessons[0].n}` })}</span>
      </Link>
    </li>
  );
}
