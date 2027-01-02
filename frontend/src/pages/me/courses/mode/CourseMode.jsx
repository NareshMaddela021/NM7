// SQL course mode (PR CM1, /me/courses/sql/...): the SQL course, one item per screen. Left of the item, the full-height
// dark navy course sidebar (CourseSidebar.jsx: Start here, Chapter 1..10, Course exam; items on a timeline). Above the
// item, a slim title line with the button that hides or shows the sidebar (one choice, remembered in this browser, the
// same on every item; it steps aside only while a coding question is open in the workspace, and on a phone it slides in
// over the page). Under every item, the bottom bar: Previous, Mark as complete (only on what you watch or read: Video,
// Cheat sheet, the readings and the Introduction; on a Video with an uploaded video only once 90 per cent of it was
// really watched, Plan SQL-COURSE-FIX A2) and Next unit.
// The screens (each its own chunk, loaded when it opens): a) Video (VideoScreen), b) Cheat sheet and readings
// (ReadingScreen), c) MCQ practice (McqScreen), d) Coding practice list and e) one coding question in the SQL practice
// workspace (CodingScreen, Workspace; the Assignment opens in the same workspace), the chapter's Grand assignment and
// Chapter quiz (ChapterScreen) and f) the Course exam (ExamScreen: #593's locked page). The order and the data come
// from sources.js (CM2-CM4 contracts, with fallbacks); progress follows the course's existing rules (progress.js).
// Nothing in the course mode links to Practice (/me/practice).
import { Suspense, lazy, useCallback, useEffect, useMemo, useState } from 'react';
import { Link, Navigate, useLocation } from 'react-router-dom';
import { IcArrowLeft, IcArrowRight, IcPanelLeft } from '../../../../components/icons';
import { courseById } from '../../../../lib/lessons';
import { lazyRetry } from '../../../../lib/chunks';
import { useMedia } from '../../../../lib/useMedia';
import { NARROW_QUERY, menuOpen, readSessionChoice, saveSessionChoice } from '../../../../lib/courseFit';
import { MARKABLE, buildItems, buildRows, firstOpen, itemOfLocation, nextItem, prevItem } from './items';
import { modeOf } from './courseConfig';
import { loadVideoMap } from '../../../../lib/lessons/videos';
import { useCourseProgress, useLessonRecord } from './progress';
import { storeOf } from './localStore';
import CourseSidebar from './CourseSidebar';
import '../../../../styles/courses.css';
import './mode.css';

const VideoScreen = lazy(lazyRetry(() => import('./VideoScreen')));
const ReadingScreen = lazy(lazyRetry(() => import('./ReadingScreen')));
const McqScreen = lazy(lazyRetry(() => import('./McqScreen')));
const CodingScreen = lazy(lazyRetry(() => import('./CodingScreen')));
const ChapterScreen = lazy(lazyRetry(() => import('./ChapterScreen')));
const ExamScreen = lazy(lazyRetry(() => import('./ExamScreen')));
const SCREENS = { video: VideoScreen, reading: ReadingScreen, syllabus: ReadingScreen, intro: ReadingScreen, mcq: McqScreen, coding: CodingScreen, assignment: CodingScreen, grand: ChapterScreen, chquiz: ChapterScreen, exam: ExamScreen };
// PLAN DSA-BEGINNER: the DSA course's own screens (./dsa: no database, the code panel's language switch, Python and
// JavaScript run here); the Course exam is the same screen
const DsaVideo = lazy(lazyRetry(() => import('./dsa/DsaVideoScreen')));
const DsaReading = lazy(lazyRetry(() => import('./dsa/DsaReadingScreen')));
const DsaMcq = lazy(lazyRetry(() => import('./dsa/DsaMcqScreen')));
const DsaCoding = lazy(lazyRetry(() => import('./dsa/DsaCodingScreen')));
const DsaChapter = lazy(lazyRetry(() => import('./dsa/DsaChapterScreen')));
const DSA_SCREENS = { video: DsaVideo, reading: DsaReading, syllabus: DsaReading, intro: DsaReading, mcq: DsaMcq, coding: DsaCoding, assignment: DsaCoding, grand: DsaChapter, chquiz: DsaChapter, exam: ExamScreen };
// PR EXCEL-L: the Excel course uses the DSA screens, with its own Video (the step-through on nm7's sheet) and Practice
// (formula tasks; a lesson not upgraded yet keeps its old tasks) screens
const XlVideo = lazy(lazyRetry(() => import('./dsa/XlVideoScreen')));
const XlCoding = lazy(lazyRetry(() => import('./dsa/XlCodingScreen')));
const EXCEL_SCREENS = { ...DSA_SCREENS, video: XlVideo, coding: XlCoding, assignment: XlCoding };
// PR APT-L: the Aptitude course uses the DSA screens, with its own Video (the step-through on the Aptitude scenes) and
// Practice (test questions; a lesson of the first course keeps its Try it and its 3 Placement aptitude questions)
const AptVideo = lazy(lazyRetry(() => import('./dsa/AptVideoScreen')));
const AptCoding = lazy(lazyRetry(() => import('./dsa/AptCodingScreen')));
const APT_SCREENS = { ...DSA_SCREENS, video: AptVideo, coding: AptCoding, assignment: AptCoding };
const SCREENS_OF = { sql: SCREENS, dsa: DSA_SCREENS, py: DSA_SCREENS, js: DSA_SCREENS, pe: DSA_SCREENS, ge: DSA_SCREENS, ag: DSA_SCREENS, pm: DSA_SCREENS, da: DSA_SCREENS, st: DSA_SCREENS, pb: DSA_SCREENS, excel: EXCEL_SCREENS, aptitude: APT_SCREENS, ml: DSA_SCREENS, dl: DSA_SCREENS, nl: DSA_SCREENS, mlops: DSA_SCREENS }; // PLAN PY: the Python (and JavaScript, Prompt engineering, GenAI engineering, Agentic AI, AI product management, Data analysis) course uses the DSA screens

export const PHONE = '(max-width: 899px)';
/** A2: the screens whose Mark as complete waits until the screen says so (the readings: until scrolled to the end). */
export const GATED = ['reading', 'syllabus', 'intro'];
const WAIT_TEXT = 'Read to the end to mark it complete';
// the sidebar hidden (1) or shown, remembered in this browser (cfg.sideKey: nm7-sqlcourse-side for SQL); SCF-2: shown
// (1) or hidden (0) in a narrow window, this session (cfg.narrowKey)
const readSide = (key) => { try { return localStorage.getItem(key) !== '1'; } catch { return true; } };
const saveSide = (key, open) => { try { localStorage.setItem(key, open ? '0' : '1'); } catch { /* not remembered */ } };

/** The sidebar shown or not: the saved choice on a computer (a Video keeps it too: picking a lesson never hides the
 *  menu and Next unit never brings it back), hidden by itself in the workspace (until the button shows it for that
 *  question), closed at first on a phone. SCF-2: on a narrow computer window (lib/courseFit.js) it is hidden by
 *  itself so the item gets the width; the button there shows it again for this browser session, and the saved choice
 *  is kept for wider windows. */
function useSidebar(itemKey, autoHide, cfg) {
  const phone = useMedia(PHONE);
  const narrow = useMedia(NARROW_QUERY) && !phone;
  const [saved, setSaved] = useState(() => readSide(cfg.sideKey));
  const [narrowOpen, setNarrowOpen] = useState(() => readSessionChoice(cfg.narrowKey));
  const [phoneOpen, setPhoneOpen] = useState(false);
  const [shownOn, setShownOn] = useState(null); // the Video item where the button showed it again
  useEffect(() => { setPhoneOpen(false); }, [itemKey]);
  const open = phone ? phoneOpen : autoHide ? shownOn === itemKey : menuOpen(saved, narrow, narrowOpen);
  const set = useCallback((v) => {
    if (phone) { setPhoneOpen(v); return; }
    if (autoHide) { setShownOn(v ? itemKey : null); return; }
    if (narrow) { setNarrowOpen(v); saveSessionChoice(cfg.narrowKey, v); return; }
    setSaved(v); saveSide(cfg.sideKey, v);
  }, [phone, narrow, autoHide, itemKey, cfg]);
  return [open, set, phone];
}

function Wait() {
  return <div className="cm-wait" aria-busy="true" data-testid="cm-wait" />;
}

/** The bar under every item: Previous, Mark as complete (what you watch or read; "Marked as complete" once done) and
 *  Next unit, as the approved mock draws it. Plan SQL-COURSE-FIX (A2): Mark as complete is offered (canMark) but waits
 *  (markWait: why, shown as its title) until it may be used: a reading scrolled to its end, a video 90% watched. */
export function BottomBar({ prev, next, canMark, marked, onMark, markWait = '' }) {
  return (
    <div className="cm-bottom" data-testid="cm-bottom">
      {prev
        ? <Link className="cm-btn cm-prev" to={prev.path} data-testid="cm-prev"><IcArrowLeft size={15} /><span>Previous</span></Link>
        : <button type="button" className="cm-btn cm-prev" disabled data-testid="cm-prev-off"><IcArrowLeft size={15} /><span>Previous</span></button>}
      <div className="cm-bottom-right">
        {canMark && <button type="button" className="cm-btn cm-btn-o cm-mark" onClick={onMark} disabled={!!markWait} title={markWait || undefined} aria-describedby={markWait ? 'cm-mark-wait' : undefined} data-testid="cm-mark">Mark as complete</button>}
        {canMark && markWait && <span id="cm-mark-wait" className="sr-only">{markWait}</span>}
        {marked && <span className="cm-btn cm-marked" data-testid="cm-marked">Marked as complete</span>}
        {next && <Link className="cm-btn cm-btn-p cm-next" to={next.path} data-testid="cm-next" aria-label={`Next unit: ${next.title}`}><span>Next unit</span><IcArrowRight size={15} /></Link>}
      </div>
    </div>
  );
}

/** courseId: 'sql' (PR CM1) or 'dsa' (PLAN DSA-BEGINNER); what differs between them is in courseConfig.js. */
export default function CourseMode({ courseId = 'sql' }) {
  const cfg = modeOf(courseId);
  const COURSE_ID = cfg.id;
  const BASE = cfg.base;
  const course = courseById(COURSE_ID);
  const { pathname, search } = useLocation();
  const [order, setOrder] = useState(null);
  const [vids, setVids] = useState({}); // B5: the uploaded videos with their real lengths
  useEffect(() => { let on = true; cfg.loadOrder().then((o) => on && setOrder(o)); loadVideoMap(COURSE_ID).then((m) => on && setVids(m || {})); return () => { on = false; }; }, [cfg, COURSE_ID]);
  const items = useMemo(() => (order ? buildItems(order, course, vids, cfg) : []), [order, course, vids, cfg]);
  const rows = useMemo(() => (order ? buildRows(order, items) : []), [order, items]);
  const progress = useCourseProgress(items, COURSE_ID);
  const loc = useMemo(() => (order ? itemOfLocation(pathname, search, items, BASE, order.redirects || {}) : null), [order, pathname, search, items, BASE]);
  const item = loc?.key ? items.find((i) => i.key === loc.key) || null : null;
  // the sidebar steps aside by itself only on an open question in the workspace (the button brings it back)
  const autoHide = (item?.screen === 'coding' || item?.screen === 'assignment') && !!loc?.q;
  const [sideOpen, setSide, phone] = useSidebar(`${item?.key || ''}${loc?.q ? `:${loc.q}` : ''}`, autoHide, cfg);
  const lessonId = item?.lessonId || (item?.kind === 'topic' ? item.firstLesson : null);
  const lr = useLessonRecord(lessonId, progress, COURSE_ID);
  const { markStart, markIntro } = storeOf(COURSE_ID);
  // A2: a reading says when Mark as complete may be used (markGate(ready), once scrolled to its end)
  const itemKey = item?.key || '';
  const [gate, setGate] = useState({ key: '', ready: false });
  const markGate = useCallback((ready) => setGate({ key: itemKey, ready: !!ready }), [itemKey]);
  useEffect(() => { if (item) document.title = `${item.lessonTitle && item.part !== 'watch' ? `${item.display} ${item.lessonTitle}: ${item.title}` : item.title} | ${cfg.brand}`; }, [item, cfg]);

  if (!order) return <div className="cm cm-loading" data-testid="cm-loading"><p className="muted" role="status">Loading the course...</p></div>;
  // the course's own address: the next item to do (once progress is known); a lesson's: its first item not done
  if (loc?.root) {
    if (progress.loading) return <div className="cm cm-loading"><p className="muted" role="status">Loading your progress...</p></div>;
    return <Navigate to={firstOpen(items, progress.isDone)?.path || `${BASE}/exam`} replace />;
  }
  if (loc?.lesson) {
    const mine = items.filter((i) => i.lessonId === loc.lesson);
    if (progress.loading) return <div className="cm cm-loading"><p className="muted" role="status">Loading your progress...</p></div>;
    return <Navigate to={(mine.find((i) => !progress.isDone(i)) || mine[0]).path} replace />;
  }
  const prev = item ? prevItem(items, item.key) : null;
  const next = item ? nextItem(items, item.key) : null;
  const done = item ? progress.isDone(item) : false;
  const markable = !!item && MARKABLE.includes(item.screen);
  const canMark = markable && !done;
  // A2: a reading waits for its end (markGate from the screen); a Video with an uploaded video is marked only once 90
  // per cent of it was really watched (VideoScreen tracks it, steps.py checks it: POST .../steps/watch
  // {watchedS, durationS, complete})
  const watch = item?.screen === 'video' && lr.watchLive?.key === item.key ? lr.watchLive : null;
  const readWait = GATED.includes(item?.screen) && !(gate.key === itemKey && gate.ready) ? WAIT_TEXT : '';
  const markWait = item?.screen !== 'video' ? readWait : !watch ? 'Loading the video' : watch.has && watch.pct < 90 ? 'Watch at least 90% of the video to mark it complete' : '';
  const mark = async () => {
    if (!item || markWait) return;
    if (watch?.has) await watch.complete?.();
    if (item.kind === 'start') { markStart(item.startId); return; }
    if (item.kind === 'topic') { markIntro(item.chapter); await lr.markRead(['topic']); return; }
    // A1: with an uploaded video the Watch step is the server's (complete with 90% watched); without one the Video item
    // is done from the step-through read (understand)
    if (item.part === 'watch') { await lr.markRead(['intro', 'understand']); progress.markLocal(item.lessonId, 'understand'); return; }
    if (item.part === 'cheatsheet') { await lr.record('cheatsheet'); progress.markLocal(item.lessonId, 'cheatsheet'); }
  };
  const Screen = item ? (SCREENS_OF[COURSE_ID] || SCREENS)[item.screen] : null;
  const ch = Number.isInteger(item?.chapter) ? order.chapters.find((c) => c.n === item.chapter) : null; // (chapter 0 too: PLAN PY)
  const exam = item?.kind === 'exam';
  const kicker = item ? (item.kind === 'start' ? 'Start here' : `Chapter ${ch?.n} · ${ch?.title || ''}`) : cfg.brand;
  // one coding question (or the assignment) open in the workspace: the workspace's own top bar replaces the title line
  // and the bottom bar, as in the mock
  const workspace = !!item && !!loc?.q && (item.screen === 'coding' || item.screen === 'assignment');
  return (
    <div className="cm" data-side={sideOpen ? 'open' : 'closed'} data-phone={phone || undefined} data-screen={workspace ? 'workspace' : item?.screen || 'none'} data-testid="course-mode">
      <CourseSidebar title={course?.title || cfg.brand} start={cfg.start || null} rowsKey={cfg.rowsKey} startLabel={cfg.startLabel} rows={rows} exams={order.exams || null} examFilterKey={cfg.examFilterKey || null} items={items} isDone={progress.isDone} exam={progress.exam} current={item?.key}
        open={sideOpen} phone={phone} onClose={() => setSide(false)} />
      <section className="cm-main" aria-labelledby="cm-h">
        <header className="cm-crumb" hidden={workspace || undefined}>
          <button type="button" className="cm-side-toggle" aria-expanded={sideOpen} aria-controls="cm-side" onClick={() => setSide(!sideOpen)}
            title="Show or hide contents" data-testid="cm-side-toggle">
            <IcPanelLeft size={16} /><span className="sr-only">{sideOpen ? 'Hide the course menu' : 'Show the course menu'}</span>
          </button>
          <span className="cm-crumb-text">
            {/* the Course exam is one crumb ("Course exam"), not "Course exam > Course Exam" */}
            {!exam && <span className="cm-kicker" data-testid="cm-kicker">{kicker}</span>}
            {!exam && <span className="cm-crumb-sep" aria-hidden="true">&rsaquo;</span>}
            <h1 className="cm-h1" id="cm-h" data-testid="cm-title">{exam ? 'Course exam' : item ? item.title : 'Not found'}</h1>
          </span>
        </header>
        <div className="cm-screen" data-testid="cm-screen">
          {!item && (
            <div className="cm-card cm-reading" role="alert" data-testid="cm-missing">
              <p>This part of the course is not here. It may have moved.</p>
              <Link className="btn btn-ink" to={BASE}>Go to the course</Link>
            </div>
          )}
          {item && Screen && (
            <Suspense fallback={<Wait />}>
              <Screen key={item.key} item={item} items={items} order={order} course={course} progress={progress} lr={lr} q={loc?.q || null} phone={phone} done={done} onMark={canMark ? mark : null} vids={vids} markGate={markGate} />
            </Suspense>
          )}
        </div>
        {item && !workspace && <BottomBar prev={prev} next={next} canMark={canMark} marked={markable && done} onMark={mark} markWait={canMark ? markWait : ''} />}
      </section>
    </div>
  );
}
