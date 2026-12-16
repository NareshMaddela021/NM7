// nm7 Courses: one lesson (/me/courses/:course/:lesson), about 5 minutes. Header: the breadcrumb (Courses > the
// course > Chapter N > Lesson n of m, n of m inside the chapter), the title and chips (level, minutes, +5 points).
// The top step bar: Step through (at your own pace), Try it (1 small query), Practise (3 nm7 problems); each turns
// green when done, and Back / Next: <step> sit under each step. A hidden first step, Video, is there only when the
// lesson's data has a video (none yet: nothing is rendered). The right column (LessonSide.jsx): Your progress, the
// chapter's lessons and quiz row, Key points, inside the Lesson info panel (LessonInfoPanel.jsx: opens and closes; a
// column from 1200 px, a slide-over below). With it closed the lesson uses the full width.
// Step through: 4 to 7 animated steps (lib/lessons/engine.js plays them, lib/lessons/player.js decides what may happen):
// Back, Next, step chips (each shows its step's title, shortened with an ellipsis, the full title on hover; only
// reached steps are clickable), Play all, Replay step, Start again, all in a bar that stays at the bottom of the screen
// (Next never moves); the step's box fits the step on screen (no empty space under a short step), Left and Right arrows
// move the steps. The lesson toolbar by the chips: Focus mode (F; the dashboard's bars, the breadcrumb and the title
// hide, the lesson takes the full width and gets bigger; Exit focus or Esc), Full screen (focus mode where a browser
// has none) and Lesson info (lessonFocus.js). Full screen (PR FS, on every lesson since PR FS-ALL) has its own layout
// (LessonFullV2.jsx: words beside a scene scaled to fit, a divider, zoom, an icon toolbar, the parts and Next lesson
// without leaving full screen); the step words are 22 / 15 px everywhere. Each step plays only
// its new part; earlier parts are shown at their end state. Each step has a label: Concept, Result, Your guess or
// Common mistake. A Guess step blocks Next until it is answered and says right or wrong. prefers-reduced-motion shows the same
// steps without movement.
// Try it (once Step through is done): a tiny query in the SQL practice editor and runner (TryIt.jsx), checked against
// the expected rows, with a hint for the common mistake. Right opens Practise.
// Practise: 3 existing nm7 SQL problems on the topic, each with Solve (the normal SQL problem page). Once Try it is
// right and at least 1 of them is solved, the lesson completes: 5 points once (backend app/lessons/router.py, which
// checks the solve too), an activity for the streak and the grid. Step through and Try it are remembered in this
// browser (lib/lessons/marks.js) so coming back from a problem page finds Practise still open.
// DSA, visually (lesson.scene "dsa"): the same page and flow. Step through plays the lesson's recorded snapshots
// (lib/lessons/dsa/play.js; DsaScene.jsx draws the stage, the code panel in Plain steps / Python / Java / C++ /
// JavaScript starting in my coding language, the tracker and the race bar; a step's "Where it's used" box sits under
// it); Try it is one small function on the coding practice runner (CodeTryIt.jsx); Practise is 3 Coding practice
// problems of the matching topic.
// Excel for data analysts (lesson.scene "excel"): the same page and flow. Step through plays the lesson's recorded
// snapshots (lib/excel/play.js; ExcelScene.jsx draws the formula bar, the sheet with coloured references, arrows, the
// fill box and padlocks, and the "How Excel works it out" tracker; a step's "Where it's used" box sits under it); Try it
// is one formula on the live sheet (ExcelTryIt.jsx), filled and checked cell by cell; Practise is 3 Excel practice
// tasks (lib/excel/tasks.js), solved on the same live sheet and saved to the account (lib/excel/store.js). The sheet
// drawing (ExcelScene.jsx) and the live sheet with its formula engine (ExcelTryIt.jsx) are files of their own, loaded
// only for an Excel lesson (the scene starts loading with the lesson file): the header, the step's words and Lesson
// info show at once, with a placeholder of the sheet's size until the drawing is there. Other lessons never load them.
// How the web works and APIs (lesson.scene "web"): New words at the top (the words this lesson teaches, from the course
// glossary); Step through plays the network scene (WebScene.jsx: boxes, flying messages, the address bar, On the wire,
// the timing bar; lib/lessons/web/play.js); Try it is one request on the request tester (WebTryIt.jsx); Practise is 3
// API practice tasks (WebPractise.jsx), solved on the server.
// Aptitude, visually (lesson.scene "apt"): the same page and flow. A New words list sits under the title (the course is
// from zero). Step through plays scene views worked out from the lesson data (lib/lessons/apt; apt/AptScene.jsx draws
// the stage with the Work done / values tracker and the Shortcut vs long way panel); Try it is one timed question
// (apt/AptTryIt.jsx); Practise is 3 Placement aptitude questions, solved when answered right there (apt/useAptSolved).
// AI basics for everyone (lesson.scene "ai"): the same page and flow, with a New words list under the title. Step
// through plays pre-written scenes (lib/lessons/ai/play.js, AiScene.jsx; no model is ever called); Try it is one of
// the AI Try it types (AiTryIt.jsx); Practise is 3 AI literacy questions, solved in Placement aptitude.
// Git and GitHub basics (lesson.scene "git"): the same page and flow, with a New words list under the title. Step through
// runs the step's commands on the simulated Git (lib/lessons/git/play.js; git/GitScene.jsx draws the command bar, the
// commit graph, the file box and the repository tracker); Try it is the safe practice terminal (git/GitTryIt.jsx);
// Practise is 3 Git practice tasks in the same terminal, saved to the account (lib/lessons/git/store.js).
// The side playground (PR L2, PlaygroundPanel.jsx): on computers the matching playground (SQL editor, coding editor,
// Excel sheet, request tester, Git terminal; none for Aptitude and AI basics) sits right of the lesson, can be resized
// and hidden (remembered in this browser); on phones it is a tab next to the lesson. Focus mode keeps it; full screen
// shows the lesson alone.
import { Suspense, lazy, useCallback, useEffect, useMemo, useReducer, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { IcArrowLeft, IcArrowRight, IcCheck, IcCheckCircle, IcChevronRight, IcClock, IcFlame, IcFocus, IcLock, IcMaximize, IcPause, IcPlay, IcRefresh, IcStar, IcUndo, IcX } from '../../../components/icons';
import { useToast } from '../../../components/ui';
import { LABELS, buildStates, framesOf } from '../../../lib/lessons/engine';
import { useApiPractice } from '../../../lib/lessons/web/tester';
import { usePracticePrefs } from '../../../lib/practicePrefs';
import { XL_PLAYER } from '../../../lib/excel/play';
import { CORE_PARTS, PAUSE_MS, afterPlay, canBack, canNext, chips, initPlayer, lessonParts, playerReducer, topBar, verdict, watchDone } from '../../../lib/lessons/player';
import { POINTS_PER_LESSON, chapterOf, coursePath, courseById, lessonPath, nextLesson, withOverrides } from '../../../lib/lessons';
import { loadLesson } from '../../../lib/lessons/load';
import { finishLesson, loadOverrides, useLessons } from '../../../lib/lessons/store';
import { getMarks, setMark } from '../../../lib/lessons/marks';
import { useCourseT } from '../../../lib/lessons/strings';
import { useCoding } from '../../../lib/codingStore';
import { lazyRetry } from '../../../lib/chunks';
import { useExcel } from '../../../lib/excel/store';
import { useAuth } from '../../../lib/auth';
import { useGitTasks } from '../../../lib/lessons/git/store';
import Scene from './Scene';
import AptNewWords from './apt/NewWords';
import useAptSolved from './apt/useAptSolved';
import LessonSide from './LessonSide';
import LessonInfoPanel, { LessonInfoButton, useLessonInfo } from './LessonInfoPanel';
import { PlaygroundSide, PlaygroundTabs, PlaygroundToggle, lessonPane, usePlayground } from './PlaygroundPanel';
import { typingIn, useFitHeight, useFocusMode, useLessonFullscreen } from './lessonFocus';
import '../../../styles/courses.css';
import '../../../styles/practice.css'; // the shared code editor's box rules (Try it), on the lesson page itself

// Each course's own scene, Try it, Practise and player load only for that course's lessons (like the Excel sheet), so
// the lesson page stays small: an SQL lesson never downloads the DSA, web, Aptitude or AI code, and the other way round.
const DsaScene = lazy(lazyRetry(() => import('./DsaScene')));
const WebScene = lazy(lazyRetry(() => import('./WebScene')));
const AptScene = lazy(lazyRetry(() => import('./apt/AptScene')));
const AiScene = lazy(lazyRetry(() => import('./AiScene')));
const AiNewWords = lazy(lazyRetry(() => import('./AiScene').then((m) => ({ default: m.NewWords }))));
const GitScene = lazy(lazyRetry(() => import('./git/GitScene')));
const GitNewWords = lazy(lazyRetry(() => import('./git/GitScene').then((m) => ({ default: m.NewWords }))));
const NewWords = lazy(lazyRetry(() => import('./NewWords')));
const TryIt = lazy(lazyRetry(() => import('./TryIt')));
const CodeTryIt = lazy(lazyRetry(() => import('./CodeTryIt')));
const WebTryIt = lazy(lazyRetry(() => import('./WebTryIt')));
const AptTryIt = lazy(lazyRetry(() => import('./apt/AptTryIt')));
const AiTryIt = lazy(lazyRetry(() => import('./AiTryIt')));
const GitTryIt = lazy(lazyRetry(() => import('./git/GitTryIt')));
const Practise = lazy(lazyRetry(() => import('./Practise')));
// Full screen (PR FS): its own chunk, fetched once a lesson is on screen (so going full screen does not wait).
const loadFullV2 = () => import('./LessonFullV2');
const LessonFullV2 = lazy(lazyRetry(loadFullV2));

// Excel lessons only: the sheet drawing and the live sheet (the formula engine) load when an Excel lesson opens.
const loadExcelScene = () => import('./ExcelScene');
const ExcelScene = lazy(lazyRetry(loadExcelScene));
const ExcelTryIt = lazy(lazyRetry(() => import('./ExcelTryIt')));

/** Where the sheet goes while its drawing loads: the formula bar and the grid's own height (ExcelGrid.jsx: a 28 px
 *  header row and 32 px rows, the bar 44 px and a 12 px gap), so nothing moves when the sheet appears. */
export const sheetHeight = (rows) => 44 + 12 + 28 + Math.max(1, rows) * 32;
function SheetPlaceholder({ rows, t }) {
  return (
    <div className="cx-sheet-skel" style={{ height: sheetHeight(rows) }} role="status" aria-busy="true" data-testid="xl-sheet-loading">
      <span className="cx-sheet-skel-bar" aria-hidden="true" />
      <span className="cx-sheet-skel-grid" aria-hidden="true" />
      <span className="sr-only">{t('cx.loadingSheet')}</span>
    </div>
  );
}
const rowsOf = (snap) => (Array.isArray(snap?.g) ? snap.g.length : 6);

/** How a lesson's steps turn into frames: the SQL engine (actions applied to a scene state), DSA or Excel (recorded snapshots). */
const SQL_PLAYER = {
  states: buildStates,
  frames: (from, step, withReveal) => framesOf(from, [...(step.actions || []), ...(withReveal ? step.reveal || [] : [])]),
  reveal: (from, step) => framesOf(from, step.reveal || []),
};
const PLAYERS = { excel: XL_PLAYER };
const PLAYER_FILES = {
  dsa: () => import('../../../lib/lessons/dsa/play').then((m) => m.DSA_PLAYER),
  web: () => import('../../../lib/lessons/web/play').then((m) => m.WEB_PLAYER),
  apt: () => import('../../../lib/lessons/apt').then((m) => m.APT_PLAYER),
  ai: () => import('../../../lib/lessons/ai/play').then((m) => m.AI_PLAYER),
  git: () => import('../../../lib/lessons/git/play').then((m) => m.GIT_PLAYER),
};
/** Loads the lesson's own player (DSA, web, Aptitude, AI, Git) before the lesson shows; SQL's and Excel's are here already. */
export async function loadPlayer(scene) {
  if (PLAYERS[scene] || !PLAYER_FILES[scene]) return;
  PLAYERS[scene] = await PLAYER_FILES[scene]();
}
const playerOf = (lesson) => PLAYERS[lesson.scene] || SQL_PLAYER;
/** Where a course's own piece goes while its file loads: the space only, nothing that moves when it arrives. */
const Wait = ({ children, h = 120 }) => <Suspense fallback={<div className="cx-wait-part" style={{ minHeight: h }} aria-busy="true" />}>{children}</Suspense>;

const reducedMotion = () => typeof window !== 'undefined' && !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;

/** Plays the frames of the step on screen; tells `onEnd` when a step (or a Guess reveal) has finished playing. */
function useStepPlayer(lesson, states, p, onEnd) {
  const eng = playerOf(lesson);
  const [view, setView] = useState(() => ({ s: states[0].before, fx: {} }));
  const [playing, setPlaying] = useState(false);
  const timer = useRef(null);
  const end = useRef(onEnd);
  end.current = onEnd;
  const play = useCallback((frames0, target) => {
    clearTimeout(timer.current);
    const frames = reducedMotion() ? [] : frames0;
    if (!frames.length) { setView({ s: target, fx: {} }); setPlaying(false); end.current?.(); return; }
    setPlaying(true);
    let i = 0;
    const tick = () => {
      if (i >= frames.length) { setView({ s: target, fx: frames[frames.length - 1].fx }); setPlaying(false); end.current?.(); return; }
      const f = frames[i];
      setView({ s: f.s, fx: f.fx });
      i += 1;
      timer.current = setTimeout(tick, f.ms);
    };
    tick();
  }, []);
  const step = lesson.steps[p.step];
  const answeredHere = p.answers[p.step] !== undefined;
  // arriving at a step (Next, Back, a chip, Replay, Start again): the step before's end state, then this step's part
  useEffect(() => {
    const st = states[p.step];
    play(eng.frames(st.before, step, answeredHere), answeredHere ? st.end : st.pre);
    return () => clearTimeout(timer.current);
  }, [p.run]); // eslint-disable-line react-hooks/exhaustive-deps
  // a Guess answered: play its reveal
  const seen = useRef({ step: p.step, answered: answeredHere });
  useEffect(() => {
    const was = seen.current;
    seen.current = { step: p.step, answered: answeredHere };
    if (was.step === p.step && !was.answered && answeredHere) play(eng.reveal(states[p.step].pre, step), states[p.step].end);
  }, [answeredHere, p.step]); // eslint-disable-line react-hooks/exhaustive-deps
  return { view, playing };
}

/** One step's words and scene: the label, Step n of m, the title, the narration, the scene, Where it's used and the
 *  Guess. The scene sits in its own box (.cx-scene-box), the part focus mode zooms. */
function StepBody({ step, k, n, t, scene, guess }) {
  return (
    <>
      <div className="cx-step-head">
        <span className={`cx-label cx-label-${step.label}`} data-testid="cx-label">{LABELS[step.label]}</span>
        <span className="small muted">{t('cx.step', { n: k + 1, m: n })}</span>
      </div>
      <h2 className="cx-step-title" id="cx-step-title">{step.title}</h2>
      <p className="cx-narration" aria-live="polite" data-testid="cx-text">{step.text}</p>
      <div className="cx-scene-box">{scene}</div>
      {step.where?.length > 0 && (
        <section className="dx-where" data-testid="dx-where">
          <h3 className="dx-h">{t('dx.where')}</h3>
          <ul>{step.where.map((w) => <li key={w}>{w}</li>)}</ul>
        </section>
      )}
      {guess}
    </>
  );
}

/** Step through's player and pieces (the scene, the Guess), shared by the page's Watch and full screen
 *  (LessonFullV2.jsx). */
function useWatchParts({ lesson, states, p, dispatch, t }) {
  const [prefs] = usePracticePrefs();
  const [codeLang, setCodeLang] = useState(() => (lesson.code?.[prefs.lang] ? prefs.lang : 'plain')); // my coding language first
  const pRef = useRef(p);
  pRef.current = p;
  const auto = useRef(null);
  const onEnd = useCallback(() => {
    clearTimeout(auto.current);
    if (afterPlay(pRef.current, lesson) === 'next') auto.current = setTimeout(() => dispatch({ type: 'next' }), PAUSE_MS);
  }, [lesson, dispatch]);
  const { view, playing } = useStepPlayer(lesson, states, p, onEnd);
  useEffect(() => () => clearTimeout(auto.current), []);
  // Play all pressed while nothing plays: go on at once
  useEffect(() => {
    if (p.auto && !playing && afterPlay(p, lesson) === 'next') dispatch({ type: 'next' });
    if (!p.auto) clearTimeout(auto.current);
  }, [p.auto]); // eslint-disable-line react-hooks/exhaustive-deps
  const step = lesson.steps[p.step];
  const v = verdict(p, lesson);
  const g = step.guess;
  const n = lesson.steps.length;
  const sceneOf = (st, frame, fx) => (lesson.scene === 'dsa'
    ? <Wait h={240}><DsaScene lesson={lesson} frame={frame} step={st} lang={codeLang} onLang={setCodeLang} t={t} /></Wait>
    : lesson.scene === 'excel'
      ? <Suspense fallback={<SheetPlaceholder rows={rowsOf(frame || lesson.start)} t={t} />}><ExcelScene lesson={lesson} frame={frame} t={t} /></Suspense>
      : lesson.scene === 'web'
        ? <Wait h={240}><WebScene lesson={lesson} view={frame} fx={fx} t={t} /></Wait>
        : lesson.scene === 'apt'
          ? <Wait h={240}><AptScene frame={frame} step={st} t={t} /></Wait>
          : lesson.scene === 'ai'
            ? <Wait h={240}><AiScene frame={frame} t={t} /></Wait>
            : lesson.scene === 'git'
              ? <Wait h={300}><GitScene frame={frame} t={t} /></Wait>
              : <Scene lesson={lesson} state={frame} fx={fx} />);
  const guess = g && (
    <div className="cx-guess" data-testid="cx-guess">
      <strong className="cx-guess-q">{g.question}</strong>
      <div className="cx-options" role="group" aria-label={g.question}>
        {g.options.map((o, k) => {
          const picked = p.answers[p.step] === k;
          const state = v && (k === g.answer ? 'right' : picked ? 'wrong' : '');
          return (
            <button key={o} type="button" className="cx-option" data-state={state || undefined} aria-pressed={picked} disabled={!!v} onClick={() => dispatch({ type: 'answer', option: k })} data-testid={`cx-opt-${k}`}>
              {state === 'right' && <IcCheck size={16} />}{state === 'wrong' && <IcX size={16} />}{o}
            </button>
          );
        })}
      </div>
      {v && (
        <p className={`cx-feedback cx-feedback-${v}`} role="status" data-testid="cx-feedback">
          {v === 'right' ? <IcCheckCircle size={18} /> : <IcX size={18} />}
          <span><strong>{v === 'right' ? t('cx.right') : t('cx.wrong')}.</strong> {v === 'right' ? g.right : g.wrong}</span>
        </p>
      )}
    </div>
  );
  return { step, n, g, v, playing, scene: sceneOf(step, view.s, view.fx), guess };
}

function Watch({ lesson, states, p, dispatch, t }) {
  const { step, n, g, v, scene, guess } = useWatchParts({ lesson, states, p, dispatch, t });
  const body = useRef(null);
  const fit = useFitHeight(body, p.step); // the box fits the step on screen (lessonFocus.js), no reserved height
  return (
    <section className="mcard cx-watch" aria-labelledby="cx-step-title">
      <div className="cx-fit" style={fit.h ? { height: fit.h } : undefined} data-moving={fit.moving || undefined} data-testid="cx-fit">
        <div className="cx-step-body" ref={body} data-testid="cx-step-body">
          <StepBody step={step} k={p.step} n={n} t={t} scene={scene} guess={guess} />
        </div>
      </div>
      {/* the bar stays at the bottom of the screen while the step scrolls, so Next never moves */}
      <div className="cx-dock" data-testid="cx-dock">
        <div className="cx-controls">
          <button type="button" className="btn btn-outline" onClick={() => dispatch({ type: 'back' })} disabled={!canBack(p)} title={t('cx.back')} data-testid="cx-back"><IcArrowLeft size={16} /><span className="cx-btn-l">{t('cx.back')}</span></button>
          <button type="button" className="btn btn-ghost" onClick={() => dispatch({ type: 'replay' })} title={t('cx.replay')} data-testid="cx-replay"><IcRefresh size={16} /><span className="cx-btn-l">{t('cx.replay')}</span></button>
          {p.auto
            ? <button type="button" className="btn btn-ghost" onClick={() => dispatch({ type: 'stop' })} title={t('cx.pause')} data-testid="cx-pause"><IcPause size={16} /><span className="cx-btn-l">{t('cx.pause')}</span></button>
            : <button type="button" className="btn btn-ghost" onClick={() => dispatch({ type: 'playAll' })} title={t('cx.playAll')} data-testid="cx-playall"><IcPlay size={16} /><span className="cx-btn-l">{t('cx.playAll')}</span></button>}
          <button type="button" className="btn btn-ghost" onClick={() => dispatch({ type: 'restart' })} title={t('cx.again')} data-testid="cx-restart"><IcUndo size={16} /><span className="cx-btn-l">{t('cx.again')}</span></button>
          <button type="button" className="btn btn-ink cx-next" onClick={() => dispatch({ type: 'next' })} disabled={!canNext(p, lesson)} data-testid="cx-next">{t('cx.nextStep')}<IcArrowRight size={16} /></button>
        </div>
        {g && !v && <p className="xs muted cx-wait" data-testid="cx-wait">{t('cx.answerFirst')}</p>}
        <ol className="cx-chips" aria-label={t('cx.steps')}>
          {chips(p, lesson).map((c) => {
            const name = chipTitle(lesson.steps[c.n - 1]); // the step's own title (shortened on screen, full on hover and for screen readers)
            return (
              <li key={c.n}>
                <button type="button" className="cx-chip" data-state={c.state} aria-current={c.state === 'now' ? 'step' : undefined} disabled={!c.clickable} onClick={() => dispatch({ type: 'go', to: c.n - 1 })} title={name} data-testid={`cx-chip-${c.n}`}>
                  <span className="cx-chip-n">{c.state === 'locked' ? <IcLock size={12} label={t('cx.notReached')} /> : c.n}</span>
                  <span className="cx-chip-l">{name}</span>
                </button>
              </li>
            );
          })}
        </ol>
      </div>
    </section>
  );
}

/** A step chip's words: the step's own title, or its label when a step has no title. */
export const chipTitle = (step) => String(step?.title || '').trim() || LABELS[step?.label] || '';

const PART_NAME = { video: 'cx.video', watch: 'cx.stepThrough', try: 'cx.try', practise: 'cx.practise' };
const PART_SUB = { video: 'cx.subVideo', watch: 'cx.subWatch', try: 'cx.subTry', practise: 'cx.subPractise' };
const TRY_SUB = { dsa: 'dx.subTry', excel: 'xl.subTry', web: 'wx.subTry', apt: 'ax.subTry', git: 'gx.subTry' };
const partSub = (lesson, k) => {
  if (lesson.scene === 'ai' && k === 'try') return `ai.subTry.${lesson.tryIt?.type}`;
  if (lesson.scene === 'ai' && k === 'practise') return 'ai.subPractise';
  if (lesson.scene === 'git' && k === 'practise') return 'gx.subPractise';
  return (k === 'try' && TRY_SUB[lesson.scene]) || PART_SUB[k];
};
const LEVELS = ['beginner', 'intermediate', 'advanced'];

export default function LessonPage() {
  const { course: courseId, lesson: lessonId } = useParams();
  const t = useCourseT();
  const course = courseById(courseId);
  const [lesson, setLesson] = useState(undefined);
  // Full screen is asked for on this wrapper, which stays while the next lesson loads, so Next lesson moves inside full
  // screen (Back to course leaves the page, and the browser leaves full screen with it). `fallback`: the browser
  // refused full screen, so the full screen layout shows in focus mode instead (kept across lessons too).
  const fsHostRef = useRef(null);
  const [fsFallback, setFsFallback] = useState(false);
  useEffect(() => {
    let on = true;
    setLesson(undefined);
    if (courseId === 'excel') loadExcelScene().catch(() => {}); // the sheet drawing loads alongside the lesson file
    Promise.all([loadLesson(courseId, lessonId), loadOverrides()])
      .then(async ([l]) => { if (l) await loadPlayer(l.scene); return l; }) // the course's own player, before the lesson shows
      .then((l) => on && setLesson(withOverrides(l)), () => on && setLesson(null)); // K3: hidden or edited by Admin
    return () => { on = false; };
  }, [courseId, lessonId]);
  let body;
  if (lesson === undefined) body = <p className="muted" role="status">{t('cx.loading')}</p>;
  else if (!lesson || !course) {
    body = (
      <div className="stack g12">
        <Link className="px-back" to="/me/courses"><IcArrowLeft size={16} />{t('cx.title')}</Link>
        <p className="mcard mcard-tight" role="alert">{t('cx.notHere')}</p>
      </div>
    );
  } else body = <Lesson key={lesson.id} lesson={lesson} course={course} fsHost={{ ref: fsHostRef, fallback: fsFallback, setFallback: setFsFallback }} />;
  return <div className="cx-fs-host" ref={fsHostRef} data-testid="cx-fs-host">{body}</div>; // display: contents until full screen
}

/** The hidden first step: a lesson's own video (served by nm7), shown only when its data has one. */
function VideoPart({ lesson, t }) {
  const v = lesson.video;
  return (
    <section className="mcard cx-video" aria-labelledby="cx-video-h" data-testid="cx-video">
      <h2 className="mcard-title" id="cx-video-h">{v.title || t('cx.video')}</h2>
      <video className="cx-video-el" controls preload="metadata" src={v.src} poster={v.poster || undefined}>
        {v.captions && <track kind="captions" src={v.captions} srcLang="en" label="English" default />}
      </video>
    </section>
  );
}

/** Lesson complete: +5 points (when they were given now or before), the streak kept, Next lesson, Back to course. */
function Complete({ t, points, next, course }) {
  return (
    <section className="mcard mcard-accent cx-complete" role="status" data-testid="cx-complete">
      <span className="cx-complete-ic"><IcCheckCircle size={28} /></span>
      <div className="stack g8">
        <h2 className="mcard-title">{t('cx.complete')}</h2>
        <div className="cx-head-chips">
          {points > 0 && <span className="mchip mchip-ok" data-testid="cx-complete-points"><IcStar size={14} />{t('cx.points', { n: points })}</span>}
          <span className="mchip mchip-warn"><IcFlame size={14} />{t('cx.streak')}</span>
        </div>
        <div className="cx-controls">
          {next && <Link className="btn btn-ink" to={lessonPath(course.id, next.id)} data-testid="cx-next-lesson">{t('cx.nextLesson')}: {next.title}<IcArrowRight size={16} /></Link>}
          <Link className="btn btn-outline" to={coursePath(course.id)} data-testid="cx-back-course">{t('cx.backCourse')}</Link>
        </div>
      </div>
    </section>
  );
}

function Lesson({ lesson, course, fsHost }) {
  const t = useCourseT();
  const toast = useToast();
  const states = useMemo(() => playerOf(lesson).states(lesson), [lesson]);
  const [p, dispatch] = useReducer(useMemo(() => playerReducer(lesson), [lesson]), undefined, initPlayer);
  const marks = useMemo(() => getMarks(lesson.id), [lesson.id]);
  const parts = lessonParts(lesson);
  const [part, setPart] = useState(() => (marks.tried ? 'practise' : parts[0]));
  const [tried, setTried] = useState(marks.tried);
  const [videoSeen, setVideoSeen] = useState(false);
  const tries = useRef(marks.tries || 0);
  const [save, setSave] = useState({ state: 'idle' }); // idle | saving | saved { points } | failed { msg }
  const progress = useLessons();
  const coding = useCoding();
  const excel = useExcel(lesson.course === 'excel'); // Excel lessons: Practise is Excel tasks (lib/excel/store.js)
  const api = useApiPractice(lesson.scene === 'web'); // How the web works and APIs: its Practise is API practice tasks
  const gitTasks = useGitTasks(lesson.course === 'git'); // Git and GitHub basics: its Practise is Git tasks in the practice terminal
  const aptSolved = useAptSolved(lesson.scene === 'apt' || lesson.scene === 'ai' ? lesson.practice : null); // Aptitude, AI basics: Placement aptitude answers
  const solvedList = (lesson.course === 'git' ? gitTasks.solved : lesson.course === 'excel' ? excel.solved : lesson.scene === 'web' ? api.solved : lesson.scene === 'apt' || lesson.scene === 'ai' ? aptSolved : coding.solved) || [];
  const wasDone = !!progress.done[lesson.id];
  const watched = watchDone(p, lesson) || marks.watched;
  const complete = wasDone || save.state === 'saved';
  const bar = topBar({ p, lesson, part, watched, tried, complete, videoSeen });
  const stepsDone = CORE_PARTS.filter((k) => bar[k].done).length;
  const next = nextLesson(course.id, lesson.id);
  const ch = chapterOf(course, lesson.chapter);
  const level = LEVELS.includes(lesson.level) ? lesson.level : 'beginner';
  const solvedHere = lesson.practice.filter((id) => solvedList.includes(id));
  const head = useRef(null);
  const info = useLessonInfo(); // the Lesson info panel (LessonInfoPanel.jsx)
  const pg = usePlayground(lesson); // the side playground (PR L2)
  // Focus mode, Full screen and the keys (lessonFocus.js); a browser without full screen gets focus mode instead
  const uid = useAuth().user?.id;
  const [focus, setFocus] = useFocusMode(uid);
  const screen = useLessonFullscreen(fsHost.ref, () => { setFocus(true); fsHost.setFallback(true); toast?.(t('cx.fullFallback')); });
  const v2 = screen.full || fsHost.fallback; // full screen (PR FS): its own layout, LessonFullV2.jsx
  useEffect(() => { loadFullV2().catch(() => {}); }, []);
  const exitV2 = () => {
    if (screen.full) screen.toggle();
    else { fsHost.setFallback(false); setFocus(false); }
  };
  const { hide: hideInfo } = info;
  useEffect(() => { if (focus) hideInfo(); }, [focus, hideInfo]); // the lesson takes the full width; Lesson info opens again from its button
  useEffect(() => { if (pg.mode === 'side') hideInfo(); }, [pg.mode, hideInfo]); // the playground takes the right; Lesson info opens again from its button
  const keys = useRef(null);
  keys.current = { p, part, focus, overlay: info.open && !info.wide, fallback: fsHost.fallback, leaveFallback: () => fsHost.setFallback(false) };
  useEffect(() => {
    const onKey = (e) => {
      if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey || typingIn(e.target)) return;
      const k = keys.current;
      if (e.key === 'f' || e.key === 'F') { e.preventDefault(); setFocus((v) => !v); return; }
      if (e.key === 'Escape') {
        // an open slide-over or dialog closes first; full screen is left by the browser itself
        if (k.focus && !k.overlay && !document.querySelector('[role="dialog"]')) setFocus(false);
        if (k.fallback && !k.overlay && !document.querySelector('[role="dialog"]')) k.leaveFallback(); // the full screen layout in focus mode
        return;
      }
      if (k.part !== 'watch') return;
      if (e.key === 'ArrowRight' && canNext(k.p, lesson)) { e.preventDefault(); dispatch({ type: 'next' }); }
      else if (e.key === 'ArrowLeft' && canBack(k.p)) { e.preventDefault(); dispatch({ type: 'back' }); }
    };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [lesson, setFocus]);
  useEffect(() => { if (watchDone(p, lesson)) setMark(lesson.id, { watched: true }); }, [p, lesson]);
  const go = (k) => {
    if (!bar[k]?.open) return;
    if (part === 'video') setVideoSeen(true);
    setPart(k);
    if (!v2) head.current?.scrollIntoView?.({ block: 'start', behavior: reducedMotion() ? 'auto' : 'smooth' });
  };
  const onSolved = useCallback((n) => {
    tries.current = n;
    setTried(true);
    setMark(lesson.id, { tried: true, tries: n });
  }, [lesson.id]);
  const finish = useCallback(async () => {
    setSave({ state: 'saving' });
    try {
      const r = await finishLesson(lesson.id, tries.current);
      setSave({ state: 'saved', points: r?.points || 0 });
      if (r?.points) toast?.(`${t('cx.complete')}. ${t('cx.points', { n: r.points })}`);
      progress.reload?.();
    } catch (e) {
      setSave({ state: 'failed', msg: e?.code === 'practice_first' ? t('cx.practiseFirst') : t('cx.saveFailed') });
    }
  }, [lesson.id]); // eslint-disable-line react-hooks/exhaustive-deps
  // the lesson completes once Try it is right and at least 1 of the 3 practice problems is solved
  useEffect(() => {
    if (!wasDone && !progress.loading && tried && solvedHere.length > 0 && save.state === 'idle') finish();
  }, [wasDone, progress.loading, tried, solvedHere.length, save.state, finish]);
  const i = parts.indexOf(part);
  const prev = parts[i - 1];
  const after = parts[i + 1];
  // points shown in the completion box: given now, or earned before (a lesson's points are given once)
  const shownPoints = save.state === 'saved' ? save.points : wasDone ? POINTS_PER_LESSON : 0;
  const tryEl = <Wait h={260}>{lesson.scene === 'dsa'
    ? <CodeTryIt lesson={lesson} t={t} onSolved={onSolved} solved={tried} />
    : lesson.scene === 'excel'
      ? <Suspense fallback={<SheetPlaceholder rows={rowsOf({ g: (lesson.tryIt?.sheet || lesson.sheet)?.rows })} t={t} />}><ExcelTryIt lesson={lesson} t={t} onSolved={onSolved} solved={tried} /></Suspense>
      : lesson.scene === 'web'
        ? <WebTryIt lesson={lesson} t={t} onSolved={onSolved} solved={tried} />
        : lesson.scene === 'apt'
          ? <AptTryIt lesson={lesson} t={t} onSolved={onSolved} solved={tried} />
          : lesson.scene === 'ai'
            ? <AiTryIt lesson={lesson} t={t} onSolved={onSolved} solved={tried} />
            : lesson.scene === 'git'
              ? <GitTryIt lesson={lesson} t={t} onSolved={onSolved} solved={tried} />
              : <TryIt lesson={lesson} t={t} onSolved={onSolved} solved={tried} />}</Wait>;
  const practiseEl = (
    <>
      <Wait h={200}><Practise lesson={lesson} t={t} solved={solvedList} /></Wait>
      {save.state === 'saving' && <p className="small muted" role="status">{t('cx.saving')}</p>}
      {save.state === 'failed' && (
        <p className="cx-feedback cx-feedback-wrong" role="alert" data-testid="cx-save-failed">
          <span>{save.msg}</span>
          <button type="button" className="btn btn-outline" onClick={finish}>{t('cx.retry')}</button>
        </p>
      )}
      {complete && <Complete t={t} points={shownPoints} next={next} course={course} />}
    </>
  );
  if (v2) {
    return (
      <Suspense fallback={<div className="cx-fs2" aria-busy="true" />}>
        <LessonFullV2 t={t} lesson={lesson} course={course} states={states} p={p} dispatch={dispatch} uid={uid}
          parts={parts} part={part} bar={bar} go={go} partName={(k) => t(PART_NAME[k])} next={next}
          focus={focus} setFocus={setFocus} full={screen.full} onExit={exitV2} useWatch={useWatchParts}
          watched={watchDone(p, lesson)}
          partEl={part === 'video' ? <VideoPart lesson={lesson} t={t} /> : part === 'try' ? tryEl : part === 'practise' ? practiseEl : null} />
      </Suspense>
    );
  }
  return (
    <div className="stack g16 cx-page" ref={head} data-info={info.open ? 'open' : 'closed'} data-focus={focus ? 'on' : undefined} data-pg={pg.mode}>
      <header className="cx-lesson-head">
        <nav aria-label={t('cx.crumbs')}>
          <ol className="cx-crumbs" data-testid="cx-crumbs">
            <li><Link to="/me/courses">{t('cx.title')}</Link></li>
            <li><IcChevronRight size={14} className="cx-sep" /><Link to={coursePath(course.id)}>{course.title}</Link></li>
            <li><IcChevronRight size={14} className="cx-sep" /><Link to={coursePath(course.id)}>{t('cx.chapterN', { n: lesson.chapter })}</Link></li>
            <li aria-current="page"><IcChevronRight size={14} className="cx-sep" />{t('cx.lessonOf', { n: lesson.n, m: ch?.lessons.length || lesson.n })}</li>
          </ol>
        </nav>
        <h1 className="display me-h1 cx-h1">{lesson.title}</h1>
        <p className="small muted cx-goal">{lesson.goal}</p>
        {lesson.scene === 'apt' && <AptNewWords words={lesson.newWords} t={t} />}
        {lesson.scene === 'ai' && <Wait h={0}><AiNewWords lesson={lesson} t={t} /></Wait>}
        {lesson.scene === 'git' && <Wait h={0}><GitNewWords lesson={lesson} t={t} /></Wait>}
        <div className="cx-head-meta">
          <div className="cx-head-chips" data-testid="cx-head-chips">
            <span className="mchip mchip-accent">{t(`cx.lvl.${level}`)}</span>
            <span className="mchip mchip-neutral"><IcClock size={14} />{t('cx.minutes', { n: lesson.minutes })}</span>
            <span className="mchip mchip-ok"><IcStar size={14} />{t('cx.points', { n: POINTS_PER_LESSON })}</span>
          </div>
          <div className="cx-tools" role="group" aria-label={t('cx.view')} data-testid="cx-tools">
            <button type="button" className="btn btn-outline cx-tool" aria-pressed={focus} title={t('cx.focusKey')} onClick={() => setFocus(!focus)} data-testid="cx-focus">
              {focus ? <IcX size={16} /> : <IcFocus size={16} />}<span>{focus ? t('cx.focusExit') : t('cx.focusMode')}</span>
            </button>
            <button type="button" className="btn btn-outline cx-tool" onClick={screen.toggle} data-testid="cx-full">
              <IcMaximize size={16} /><span>{t('cx.fullScreen')}</span>
            </button>
            <PlaygroundToggle pg={pg} t={t} />
            <LessonInfoButton info={info} t={t} />
          </div>
        </div>
      </header>
      {lesson.scene !== 'apt' && lesson.scene !== 'ai' && lesson.scene !== 'git' && lesson.newWords?.length > 0 && <Wait h={0}><NewWords words={lesson.newWords} t={t} /></Wait>}
      <nav className="cx-topbar" aria-label={t('cx.lessonSteps')}>
        <ol style={{ '--parts': parts.length }}>
          {parts.map((k, n) => (
            <li key={k}>
              <button type="button" data-state={bar[k].state} data-done={bar[k].done || undefined} aria-current={bar[k].state === 'now' ? 'step' : undefined} disabled={!bar[k].open} onClick={() => go(k)} data-testid={`cx-part-${k}`}>
                <span className="cx-part-n">{bar[k].done ? <IcCheck size={14} label={t('cx.doneMark')} /> : n + 1}</span>
                <span className="cx-part-t"><span className="cx-part-l">{t(PART_NAME[k])}</span><span className="cx-part-s">{t(partSub(lesson, k))}</span></span>
              </button>
            </li>
          ))}
        </ol>
      </nav>
      <PlaygroundTabs pg={pg} t={t} />
      <div className="cx-layout" data-pg={pg.mode}>
        <div className="cx-main stack g16" {...lessonPane(pg)}>
          {part === 'video' && <VideoPart lesson={lesson} t={t} />}
          {part === 'watch' && (
            <>
              <Watch lesson={lesson} states={states} p={p} dispatch={dispatch} t={t} />
              {watchDone(p, lesson) && (
                <section className="mcard mcard-accent cx-recap" data-testid="cx-recap">
                  <h2 className="mcard-title">{t('cx.recap')}</h2>
                  <ul>{lesson.recap.map((r) => <li key={r}><IcCheckCircle size={16} /><span>{r}</span></li>)}</ul>
                </section>
              )}
            </>
          )}
          {part === 'try' && tryEl}
          {part === 'practise' && practiseEl}
          <div className="cx-controls cx-stepnav" data-testid="cx-stepnav">
            {prev
              ? <button type="button" className="btn btn-outline" onClick={() => go(prev)} data-testid="cx-nav-back"><IcArrowLeft size={16} />{t('cx.toCourse')}</button>
              : <Link className="btn btn-outline" to={coursePath(course.id)} data-testid="cx-nav-back"><IcArrowLeft size={16} />{t('cx.toCourse')}</Link>}
            {after && (
              <button type="button" className="btn btn-ink cx-next" onClick={() => go(after)} disabled={!bar[after].open} data-testid="cx-nav-next">
                {t('cx.nextTo', { s: t(PART_NAME[after]) })}<IcArrowRight size={16} />
              </button>
            )}
          </div>
          {after === 'practise' && !bar.practise.open && <p className="xs muted cx-wait" data-testid="cx-practise-locked">{t('cx.practiseLocked')}</p>}
        </div>
        <PlaygroundSide pg={pg} lesson={lesson} t={t} />
        <LessonInfoPanel info={info} t={t}>
          <LessonSide course={course} lesson={lesson} done={progress.done} stepsDone={stepsDone} stepsTotal={CORE_PARTS.length} quizzes={progress.quizzes} t={t} />
        </LessonInfoPanel>
      </div>
    </div>
  );
}
