// nm7 Courses, the lesson playlist (PR L7): the dark panel left of every lesson (in place of the old step bar). The
// chapter's title, "N of M done · about X hours" and a bar; the Topic intro row (where the course has topic intros);
// each live lesson as a row with its parts done ("3.2 INNER JOIN 4/6") that opens to list its parts (Intro card, Video,
// Step-through, Cheat sheet, Quiz, Coding practice, Assignment: only those it has), each with a tick and its time; the
// lesson on screen stays open; then the chapter's Grand assignment and Chapter quiz. Any row opens its part: a part of
// this lesson at once, another lesson's part on that lesson's page (?part=), the chapter's two on this page.
// PlaylistNav is the bar under the part: Previous, Mark as done (only for the parts you read or watch) and Next (always
// the next row). The rows and their order: lib/lessons/playlist.js. Its own chunk, loaded with the lesson page.
// Hidden with the Lessons button (remembered in this browser); on a phone it slides in over the lesson.
import { useEffect, useMemo, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { IcArrowLeft, IcArrowRight, IcBook, IcCheck, IcCheckCircle, IcChevronDown, IcChevronRight, IcClock, IcLock, IcStar, IcTarget, IcTrophy, IcX } from '../../../components/icons';
import { chapterOf, coursePath, lessonPath, nextLesson } from '../../../lib/lessons';
import { loadExtras } from '../../../lib/lessons/extras';
import { loadLessonIntros } from '../../../lib/lessons/extras/intros';
import { quizListed } from '../../../lib/lessons/quizLite';
import { LIVE } from '../../../services/http';
import { PART_MINUTES, READ_PARTS, aboutTime, chapterRows, lessonDoneCount, lessonParts, nextRow, prevRow, rowIdOf } from '../../../lib/lessons/playlist';

/** The playlist's own words (English; the lesson page's other words stay in lib/lessons/stepStrings.js). */
export const PL_WORDS = {
  topic: 'Topic intro', intro: 'Intro card', watch: 'Video', understand: 'Step-through', cheatsheet: 'Cheat sheet', quiz: 'Quiz',
  practise: 'Coding practice', practice: 'Practice', assignment: 'Assignment', grand: 'Grand assignment', chquiz: 'Chapter quiz',
};
const CODE_COURSES = ['sql', 'dsa', 'py', 'js'];
/** A part's name in the playlist (Coding practice is Practice in the courses without code). */
export const partLabel = (k, courseId) => (k === 'practise' && !CODE_COURSES.includes(courseId) ? PL_WORDS.practice : PL_WORDS[k] || k);
const minutesText = (k) => `${PART_MINUTES[k] || 0} min`;

/* ---------- what the chapter has (cached for the visit: every lesson of the chapter shares it) ---------- */

const infoCache = new Map();
/** A lesson's parts for the playlist, from its extras and intros (no lesson file is loaded for another lesson). */
function loadInfo(courseId, entry) {
  const key = `${courseId}/${entry.id}`;
  if (!infoCache.has(key)) {
    infoCache.set(key, Promise.all([loadExtras(courseId, entry.id), loadLessonIntros(courseId, entry.id).catch(() => ({}))])
      .then(([x, ix]) => {
        const extras = { ...(x || {}), lessonIntro: ix?.lessonIntro || null, topicIntro: ix?.topicIntro || null };
        return { parts: lessonParts(entry, extras), topic: !!ix?.topicIntro };
      }, () => ({ parts: lessonParts(entry, null), topic: false })));
  }
  return infoCache.get(key);
}
const grandCache = new Map();
/** The chapter's grand assignments for this course ({ chapter: { title, passed } }); none in the preview build. */
function loadGrands(courseId) {
  if (!LIVE) return Promise.resolve({});
  if (!grandCache.has(courseId)) {
    grandCache.set(courseId, import('../../../lib/lessons/exam').then((m) => m.loadGrandList(courseId)).then((r) => r?.chapters || {}, () => { grandCache.delete(courseId); return {}; }));
  }
  return grandCache.get(courseId);
}
const examCache = new Map();
/** The course exam's summary for this course (GET /api/me/course-exams), or null (no exam, or the preview build). */
function loadCourseExam(courseId) {
  if (!LIVE) return Promise.resolve(null);
  if (!examCache.has(courseId)) {
    examCache.set(courseId, import('../../../lib/lessons/exam').then((m) => m.loadExams()).then((r) => r?.exams?.[courseId] || null, () => { examCache.delete(courseId); return null; }));
  }
  return examCache.get(courseId);
}
/** For tests: forget what was loaded. */
export const _resetPlaylist = () => { infoCache.clear(); grandCache.clear(); examCache.clear(); };

const EXAM_PATH = (courseId) => `/me/courses/${courseId}/exam`;
/** The course exam, the last row (shown where the course has an exam). Locked (`exam.locked`, set by the server until
 *  every chapter is complete): a padlock, "N of M chapters complete" and no way to start it; without the field
 *  (a server before the lock) it is open. Passed: ticked. */
export function ExamRow({ courseId, exam, onPick }) {
  if (!exam) return null;
  const locked = exam.locked === true;
  const n = Number.isFinite(exam.chapters_done) && Number.isFinite(exam.chapters_total) ? `${exam.chapters_done} of ${exam.chapters_total} chapters complete` : '';
  const next = locked && exam.next && typeof exam.next.path === 'string' && exam.next.path.startsWith('/me/courses/') ? exam.next : null;
  const icon = exam.passed ? <span className="ls-pl-tick" data-done><IcCheck size={14} label="Done" /></span> : <span className="ls-pl-tick">{locked ? <IcLock size={13} label="Locked" /> : <IcTrophy size={13} />}</span>;
  return (
    <li className="ls-pl-exam" data-locked={locked || undefined}>
      {locked
        ? (
          <span className="ls-pl-row ls-pl-off" aria-disabled="true" data-testid="ls-pl-exam">
            {icon}<span className="ls-pl-name">Course exam<span className="ls-pl-lock">Locked: finish all chapters to open the exam{n ? `. ${n}` : ''}</span></span>
          </span>
        )
        : (
          <Link className="ls-pl-row" to={EXAM_PATH(courseId)} onClick={onPick} data-done={exam.passed || undefined} data-testid="ls-pl-exam">
            {icon}<span className="ls-pl-name">Course exam</span><span className="ls-pl-time"><IcClock size={12} />{exam.minutes ? `${exam.minutes} min` : ''}</span>
          </Link>
        )}
      {next && <Link className="ls-pl-next" to={next.path} onClick={onPick} data-testid="ls-pl-exam-next">Next: {next.title || 'the next part'}</Link>}
    </li>
  );
}
function useCourseExam(courseId) {
  const [exam, setExam] = useState(null);
  useEffect(() => { let on = true; loadCourseExam(courseId).then((x) => on && setExam(x)); return () => { on = false; }; }, [courseId]);
  return exam;
}

/** The chapter's rows and what each lesson has: { ch, rows, info, topicOf, grand }. The lesson on screen uses its own
 *  file and extras (so its Video shows when it has one); the others their extras and intros. */
export function useChapter({ course, lesson, extras, grandPassed }) {
  const ch = chapterOf(course, lesson.chapter);
  const [info, setInfo] = useState({});
  const [grands, setGrands] = useState({});
  const here = useMemo(() => ({ parts: lessonParts(lesson, extras), topic: !!extras?.topicIntro }), [lesson, extras]);
  useEffect(() => {
    let on = true;
    const others = (ch?.lessons || []).filter((l) => l.live && l.id !== lesson.id);
    Promise.all(others.map((l) => loadInfo(course.id, l).then((x) => [l.id, x]))).then((list) => on && setInfo(Object.fromEntries(list)));
    loadGrands(course.id).then((g) => on && setGrands(g));
    return () => { on = false; };
  }, [course.id, lesson.id, ch]);
  const all = { ...info, [lesson.id]: here };
  const first = ch?.lessons.find((l) => l.live);
  const topicOf = first && all[first.id]?.topic ? first.id : null;
  const grand = ch ? grands[ch.id] || null : null;
  const g = grand ? { ...grand, passed: !!grand.passed || !!grandPassed } : null;
  const chquiz = !!ch?.quiz && quizListed(course.id, ch.quiz);
  const rows = ch ? chapterRows({ lessons: ch.lessons, info: all, topicOf, grand: !!g, chquiz }) : [];
  return { ch, rows, info: all, topicOf, grand: g, chquiz };
}

/** Which rows are done: this lesson's from the page (`done`), the others from the saved steps (progress.steps), a
 *  lesson complete before the steps with every part done. */
function useDone({ lesson, done, progress, ch, topicOf, grand }) {
  return (row) => {
    if (row.kind === 'grand') return !!grand?.passed;
    if (row.kind === 'chquiz') return !!progress?.quizzes?.[ch?.quiz]?.passed;
    const mine = row.lesson === lesson.id;
    if (mine) return !!done[row.part]; // the page's own view (a lesson complete before the steps: its old steps done)
    if (progress?.done?.[row.lesson]) return true;
    return (progress?.steps?.[row.lesson] || []).includes(row.part) || (row.kind === 'topic' && topicOf === lesson.id && !!done.topic);
  };
}

/** Opens a row: a part of this lesson at once; another lesson's part on its page. */
function useOpen({ course, lesson, go }) {
  const navigate = useNavigate();
  return (row) => {
    if (!row) return;
    if (row.kind === 'grand' || row.kind === 'chquiz' || row.lesson === lesson.id) { go(row.part); return; }
    navigate(`${lessonPath(course.id, row.lesson)}?part=${row.part}`);
  };
}

function Tick({ done }) {
  return <span className="ls-pl-tick" data-done={done || undefined}>{done ? <IcCheck size={14} label="Done" /> : null}</span>;
}

export default function LessonPlaylist({ course, lesson, extras, done, complete, part, go, progress, grandPassed, open, phone, onClose }) {
  const c = useChapter({ course, lesson, extras, grandPassed });
  const { ch, rows, info, topicOf, grand, chquiz } = c;
  const isDone = useDone({ lesson, done, progress, ch, topicOf, grand });
  const openRow = useOpen({ course, lesson, go });
  const [expanded, setExpanded] = useState(() => new Set([lesson.id]));
  const exam = useCourseExam(course.id);
  useEffect(() => { // on a phone, Esc closes the slide-in
    if (!phone || !open) return undefined;
    const onKey = (e) => { if (e.key === 'Escape') { e.preventDefault(); onClose?.(); } };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [phone, open, onClose]);
  if (!ch) return null;
  const nowId = rowIdOf(lesson.id, part);
  const pick = (row) => { openRow(row); if (phone) onClose?.(); };
  const lessonsDone = ch.lessons.filter((l) => progress?.done?.[l.id] || (l.id === lesson.id && complete)).length;
  const minutes = rows.reduce((n, r) => n + (PART_MINUTES[r.part] || 0), 0);
  const pct = ch.lessons.length ? Math.round((lessonsDone / ch.lessons.length) * 100) : 0;
  const toggle = (id) => setExpanded((s) => { const n = new Set(s); if (n.has(id)) n.delete(id); else n.add(id); return n; });
  const rowBtn = (row, label, testid, icon) => {
    const d = isDone(row);
    const now = row.id === nowId;
    return (
      <li key={row.id}>
        <button type="button" className="ls-pl-row" data-done={d || undefined} data-state={now ? 'now' : d ? 'done' : 'todo'} aria-current={now ? 'step' : undefined}
          onClick={() => pick(row)} data-testid={testid}>
          {icon || <Tick done={d} />}
          <span className="ls-pl-name">{label}</span>
          <span className="ls-pl-time"><IcClock size={12} />{minutesText(row.part)}</span>
          {icon && d && <span className="sr-only">Done</span>}
        </button>
      </li>
    );
  };
  return (
    <>
      {phone && open && <button type="button" className="ls-pl-backdrop" aria-label="Close the lessons list" onClick={onClose} data-testid="ls-pl-backdrop" />}
      <nav className="ls-pl" aria-label="Lessons in this chapter" data-open={open ? 'true' : 'false'} data-phone={phone || undefined} data-testid="ls-playlist" hidden={!open && !phone}>
        <div className="ls-pl-head">
          <div className="ls-pl-top">
            <span className="ls-pl-ch">Chapter {ch.n}</span>
            {phone && <button type="button" className="ls-pl-close" onClick={onClose} aria-label="Close the lessons list" data-testid="ls-pl-close"><IcX size={16} /></button>}
          </div>
          <strong className="ls-pl-title" data-testid="ls-pl-title">{ch.title}</strong>
          <span className="ls-pl-sum" data-testid="ls-pl-summary">{lessonsDone} of {ch.lessons.length} done · {aboutTime(minutes)}</span>
          <span className="ls-pl-bar" role="progressbar" aria-valuemin={0} aria-valuemax={ch.lessons.length} aria-valuenow={lessonsDone} aria-label={`Chapter ${ch.n}`} data-testid="ls-pl-bar"><span style={{ width: `${pct}%` }} /></span>
        </div>
        <ol className="ls-pl-list">
          {topicOf && rowBtn(rows.find((r) => r.kind === 'topic'), PL_WORDS.topic, topicOf === lesson.id ? 'cx-part-topic' : 'ls-pl-topic', <span className="ls-pl-tick" data-done={isDone(rows.find((r) => r.kind === 'topic')) || undefined}>{isDone(rows.find((r) => r.kind === 'topic')) ? <IcCheck size={14} label="Done" /> : <IcBook size={13} />}</span>)}
          {ch.lessons.map((l) => {
            if (!l.live) {
              return <li key={l.id}><span className="ls-pl-lesson ls-pl-off"><span className="ls-pl-n">{ch.n}.{l.n}</span><span className="ls-pl-name">{l.title}</span><span className="ls-pl-time">Coming soon</span></span></li>;
            }
            const parts = info[l.id]?.parts || [];
            const lRows = rows.filter((r) => r.kind === 'part' && r.lesson === l.id);
            const doneSet = new Set(lRows.filter(isDone).map((r) => r.part));
            const cnt = lessonDoneCount(parts, doneSet, l.id === lesson.id ? false : !!progress?.done?.[l.id]);
            const here = l.id === lesson.id;
            const isOpen = here || expanded.has(l.id);
            const all = cnt.total > 0 && cnt.done === cnt.total;
            return (
              <li key={l.id} className="ls-pl-group" data-current={here || undefined} data-done={all || undefined}>
                <button type="button" className="ls-pl-lesson" aria-expanded={isOpen} onClick={() => (here ? null : toggle(l.id))} disabled={here || undefined} data-testid={`ls-pl-lesson-${l.id}`}>
                  {isOpen ? <IcChevronDown size={14} /> : <IcChevronRight size={14} />}
                  <span className="ls-pl-n">{ch.n}.{l.n}</span>
                  <span className="ls-pl-name">{l.title}</span>
                  <span className="ls-pl-count" data-testid={`ls-pl-count-${l.id}`}>{parts.length ? `${cnt.done}/${cnt.total}` : ''}</span>
                </button>
                {isOpen && parts.length > 0 && (
                  <ol className="ls-pl-parts">
                    {lRows.map((r) => rowBtn(r, partLabel(r.part, course.id), here ? `cx-part-${r.part}` : `ls-pl-${l.id}-${r.part}`))}
                  </ol>
                )}
              </li>
            );
          })}
          {grand && rowBtn(rows.find((r) => r.kind === 'grand'), `${PL_WORDS.grand}: ${grand.title || ch.title}`, 'ls-pl-grand', <span className="ls-pl-tick" data-done={grand.passed || undefined}>{grand.passed ? <IcCheck size={14} label="Done" /> : <IcTarget size={13} />}</span>)}
          {chquiz && rowBtn(rows.find((r) => r.kind === 'chquiz'), PL_WORDS.chquiz, 'ls-pl-chquiz', <span className="ls-pl-tick" data-done={isDone(rows.find((r) => r.kind === 'chquiz')) || undefined}>{isDone(rows.find((r) => r.kind === 'chquiz')) ? <IcCheck size={14} label="Done" /> : <IcStar size={13} />}</span>)}
          <ExamRow courseId={course.id} exam={exam} onPick={phone ? onClose : undefined} />
        </ol>
      </nav>
    </>
  );
}

/** The bar under the part: Previous, Mark as done (a part you read or watch, not done yet) and Next (the next row; after
 *  the chapter's last row, the next lesson, or back to the course). */
export function PlaylistNav({ course, lesson, extras, done, complete, part, go, progress, grandPassed, onMark }) {
  const { ch, rows, topicOf, grand } = useChapter({ course, lesson, extras, grandPassed });
  const isDone = useDone({ lesson, done, progress, ch, topicOf, grand });
  const openRow = useOpen({ course, lesson, go });
  const id = rowIdOf(lesson.id, part);
  const prev = prevRow(rows, id);
  const next = nextRow(rows, id);
  const after = nextLesson(course.id, lesson.id);
  const nextOut = !next && after && after.chapter !== lesson.chapter ? after : null;
  const nameOf = (r) => {
    const l = r.lesson && r.lesson !== lesson.id && r.kind === 'part' ? ch?.lessons.find((x) => x.id === r.lesson) : null;
    return `${l ? `${l.chapter}.${l.n} ` : ''}${partLabel(r.part, course.id)}`;
  };
  const here = rows.find((r) => r.id === id);
  const canMark = READ_PARTS.includes(part) && here && !isDone(here) && !complete;
  return (
    <div className="cx-controls cx-stepnav ls-pl-nav" data-testid="cx-stepnav">
      {prev
        ? <button type="button" className="btn btn-outline" onClick={() => openRow(prev)} data-testid="cx-nav-back"><IcArrowLeft size={16} /><span>Previous<span className="ls-pl-navname">: {nameOf(prev)}</span></span></button>
        : <Link className="btn btn-outline" to={coursePath(course.id)} data-testid="cx-nav-back"><IcArrowLeft size={16} />Back to course</Link>}
      {canMark && <button type="button" className="btn btn-outline ls-pl-mark" onClick={() => onMark?.(part)} data-testid="ls-mark-done"><IcCheckCircle size={16} />Mark as done</button>}
      {next
        ? <button type="button" className="btn btn-ink cx-next" onClick={() => openRow(next)} data-testid="cx-nav-next"><span>Next<span className="ls-pl-navname">: {nameOf(next)}</span></span><IcArrowRight size={16} /></button>
        : nextOut
          ? <Link className="btn btn-ink cx-next" to={lessonPath(course.id, nextOut.id)} data-testid="cx-nav-next">Next lesson<IcArrowRight size={16} /></Link>
          : <Link className="btn btn-ink cx-next" to={coursePath(course.id)} data-testid="cx-nav-next">Back to course</Link>}
    </div>
  );
}
