// nm7 Courses: one lesson (/me/courses/:course/:lesson), about 5 minutes. Header: the breadcrumb (Courses > the
// course > Chapter N > Lesson n of m, n of m inside the chapter), the title and chips (level, minutes, +5 points).
// The step bar (PR L1, the 6-step lesson, lib/lessons/steps.js): 1 Watch (the lesson's video; "No video" and skipped
// without one), 2 Understand (Step through), 3 Cheat sheet (CheatSheet.jsx), 4 Quiz (LessonQuiz.jsx), 5 Practise (Try
// it, then the lesson's 3 nm7 problems), 6 Assignment (Assignment.jsx). Cheat sheet, Quiz and Assignment come from the
// lesson's extras file (content/courses/EXTRAS.md); without one they show "Coming soon" and do not count. A done step
// gets a tick; every step that is there opens at any time, and Back / Next: <step> sit under each step (Next always
// goes on; after the last step, Next lesson). The lesson completes (5 points once) only when every step it has is done;
// a lesson completed before the 6 steps stays complete. Each step is recorded for the account (app/lessons/steps.py).
// PR L6-SQL: before Watch, two reading steps where the lesson has them: Intro, the lesson intro card ("What is X?" in
// about a minute, Intros.jsx) above the step bar, open until Got it; Topic, the chapter's topic intro, on the chapter's
// first lesson only. Both count for completion. A lesson that moved (8.3 is now All types of keys) shows a short note
// when its address was opened straight away.
// My notes (LessonNotes.jsx) sit under every step. The right column (LessonSide.jsx): Your progress, the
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
// Practise starts with Try it: a tiny query in the SQL practice editor and runner (TryIt.jsx), checked against the
// expected rows, with a hint for the common mistake. Under it, 3 existing nm7 SQL problems on the topic, each with
// Solve (the normal SQL problem page). Practise is done once Try it is right and at least 1 of them is solved; the
// lesson's completion gives 5 points once (backend app/lessons/router.py, which checks the solve too), an activity for
// the streak and the grid. Step through and Try it are remembered in this browser (lib/lessons/marks.js) so coming back
// from a problem page finds Practise open.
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
// PR L7, the lesson playlist (LessonPlaylist.jsx, in place of the step bar): a dark panel left of the lesson with the
// chapter (N of M done, about X hours, a bar), the Topic intro row, each lesson with its parts done (opened to list its
// parts, the lesson on screen always open), the Grand assignment and the Chapter quiz; any row opens its part. The
// Lessons button hides it (remembered in this browser); on a phone it slides in over the lesson. Under the part:
// Previous, Mark as done (the parts you read or watch) and Next (the next row). Everything is solved inside the course:
// Coding practice (practise/InCoursePractise.jsx: Problem 1/2/3 tabs, each solved here with the same engine and save as
// Practice, so it counts there once; done when every problem is solved), the Quiz (done only at full marks, every
// attempt kept), the Assignment, and the chapter's Grand assignment and Chapter quiz (ChapterParts.jsx). No link on a
// course page goes to Practice. Focus mode and full screen hide the playlist.
import { Suspense, lazy, useCallback, useEffect, useMemo, useReducer, useRef, useState } from 'react';
import { Link, useLocation, useParams } from 'react-router-dom';
import { IcArrowLeft, IcArrowRight, IcCheck, IcCheckCircle, IcChevronRight, IcClock, IcFlame, IcFocus, IcLock, IcMaximize, IcPanelLeft, IcPause, IcPlay, IcRefresh, IcStar, IcUndo, IcX } from '../../../components/icons';
import { useToast } from '../../../components/ui';
import { LABELS, buildStates, framesOf } from '../../../lib/lessons/engine';
import { useApiPractice } from '../../../lib/lessons/web/tester';
import { usePracticePrefs } from '../../../lib/practicePrefs';
import { XL_PLAYER } from '../../../lib/excel/play';
import { PAUSE_MS, afterPlay, canBack, canNext, chips, initPlayer, playerReducer, verdict, watchDone } from '../../../lib/lessons/player';
import { applicableSteps, barSteps, firstStep, lessonComplete, nextStep, prevStep, stepBar, stepCount, stepsDone } from '../../../lib/lessons/steps';
import { loadExtras } from '../../../lib/lessons/extras';
import { loadLessonIntros } from '../../../lib/lessons/extras/intros';
import { MOVED_HERE } from '../../../lib/lessons/moved';
import { POINTS_PER_LESSON, chapterOf, coursePath, courseById, lessonInfo, lessonPath, nextLesson, withOverrides } from '../../../lib/lessons';
import { loadLesson } from '../../../lib/lessons/load';
import { finishLesson, loadOverrides, useLessons } from '../../../lib/lessons/store';
import { loadVideoMap, withVideo } from '../../../lib/lessons/videos';
import { loadLessonState, saveStep } from '../../../lib/lessons/stepStore';
import { getMarks, setMark } from '../../../lib/lessons/marks';
import { useStepT } from '../../../lib/lessons/stepStrings';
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
import { typingIn, useFitHeight, useFocusMode, useLessonFullscreen, usePlaylistOpen } from './lessonFocus';
import '../../../styles/courses.css';
import '../../../styles/practice.css'; // the shared code editor's box rules (Try it), on the lesson page itself
import ChapterGate from './ChapterGate'; // PR L4: a chapter my college opens later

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
// PR L7: Coding practice solved inside the lesson, the playlist and the chapter's parts: each its own chunk
const InCoursePractise = lazy(lazyRetry(() => import('./practise/InCoursePractise')));
const loadPlaylist = () => import('./LessonPlaylist');
const LessonPlaylist = lazy(lazyRetry(loadPlaylist));
const PlaylistNav = lazy(lazyRetry(() => loadPlaylist().then((m) => ({ default: m.PlaylistNav }))));
const ChapterPart = lazy(lazyRetry(() => import('./ChapterParts')));
const CHAPTER_PARTS = ['grand', 'chquiz'];
const CHAPTER_NAME = { grand: 'Grand assignment', chquiz: 'Chapter quiz' };
// The 6-step lesson's own steps (PR L1): each its own chunk, loaded when that step opens
const CheatSheet = lazy(lazyRetry(() => import('./CheatSheet')));
const LessonQuiz = lazy(lazyRetry(() => import('./LessonQuiz')));
const Assignment = lazy(lazyRetry(() => import('./Assignment')));
// PR L6-SQL: the lesson intro card and the topic intro (Intros.jsx), their own chunk, only for a lesson that has one
const LessonIntroCard = lazy(lazyRetry(() => import('./Intros').then((m) => ({ default: m.LessonIntroCard }))));
const TopicIntroPart = lazy(lazyRetry(() => import('./Intros').then((m) => ({ default: m.TopicIntroPart }))));
const LessonNotes = lazy(lazyRetry(() => import('./LessonNotes')));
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

const PART_NAME = { topic: 'ix.topic', intro: 'ix.intro', ...Object.fromEntries(['watch', 'understand', 'cheatsheet', 'quiz', 'practise', 'assignment'].map((k) => [k, `ls.${k}`])) };
/** A step's line under its name: what it is, or why it is not there ("No video", "Coming soon"). */
const READ_SUB = { topic: 'ix.subTopic', intro: 'ix.subIntro' };
const partSub = (k, missing) => (missing === 'novideo' ? 'ls.novideo' : missing ? 'ls.soon' : READ_SUB[k] || `ls.sub.${k}`);
/** Practise's own line: what its Try it is in this course, and what its problems are. */
const TRY_SUB = { dsa: 'dx.subTry', excel: 'xl.subTry', web: 'wx.subTry', apt: 'ax.subTry', git: 'gx.subTry' };
const trySub = (lesson) => (lesson.scene === 'ai' ? `ai.subTry.${lesson.tryIt?.type}` : TRY_SUB[lesson.scene] || 'cx.subTry');
const problemsSub = (lesson) => (lesson.scene === 'ai' ? 'ai.subPractise' : lesson.scene === 'git' ? 'gx.subPractise' : 'cx.subPractise');
const LEVELS = ['beginner', 'intermediate', 'advanced'];

export default function LessonPage() {
  const { course: courseId, lesson: lessonId } = useParams();
  const t = useStepT();
  const course = courseById(courseId);
  const [lesson, setLesson] = useState(undefined);
  const [extras, setExtras] = useState(null); // the lesson's Cheat sheet, Quiz and Assignment (lib/lessons/extras), or none yet
  // Full screen is asked for on this wrapper, which stays while the next lesson loads, so Next lesson moves inside full
  // screen (Back to course leaves the page, and the browser leaves full screen with it). `fallback`: the browser
  // refused full screen, so the full screen layout shows in focus mode instead (kept across lessons too).
  const fsHostRef = useRef(null);
  const [fsFallback, setFsFallback] = useState(false);
  useEffect(() => {
    let on = true;
    setLesson(undefined);
    if (courseId === 'excel') loadExcelScene().catch(() => {}); // the sheet drawing loads alongside the lesson file
    // the extras: Cheat sheet, Quiz, Assignment, and (PR L6-SQL) the intro card and the chapter's topic intro
    const intros = loadLessonIntros(courseId, lessonId).catch(() => ({}));
    Promise.all([loadLesson(courseId, lessonId), loadOverrides(), loadExtras(courseId, lessonId), intros, loadVideoMap(courseId)])
      .then(async ([l, , x, ix, vids]) => { if (l) await loadPlayer(l.scene); return [l, ix?.lessonIntro || ix?.topicIntro ? { ...(x || {}), ...ix } : x, vids]; }) // the course's own player, before the lesson shows
      .then(([l, x, vids]) => { if (on) { setExtras(x); setLesson(withVideo(withOverrides(l), vids)); } }, () => on && setLesson(null)); // K3: hidden or edited by Admin; AV: Admin's uploaded video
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
  } else body = <ChapterGate course={course} lesson={lesson}><MovedNote lessonId={lesson.id} course={course} t={t} /><Lesson key={lesson.id} lesson={lesson} extras={extras} course={course} fsHost={{ ref: fsHostRef, fallback: fsFallback, setFallback: setFsFallback }} /></ChapterGate>; // PR L4: week-by-week unlock
  return <div className="cx-fs-host" ref={fsHostRef} data-testid="cx-fs-host">{body}</div>; // display: contents until full screen
}

/** PR L6-SQL: a lesson that moved (8.3 Foreign keys is now 8.4, ...): an old link or bookmark opens the lesson now at
 *  that address, so a short note says where the old one went. Shown only when the page was opened straight from an
 *  address (not by moving inside nm7). */
function MovedNote({ lessonId, course, t }) {
  const moved = MOVED_HERE[lessonId];
  const now = moved && lessonInfo(course.id, moved.now);
  const [direct] = useState(() => typeof window !== 'undefined' && (window.history.state?.idx ?? 0) === 0);
  if (!now || !direct) return null;
  return (
    <p className="mcard mcard-tight small ix-moved" role="note" data-testid="ix-moved">
      <span>{t('ix.moved', { was: moved.was, n: `${now.chapter}.${now.n}` })}</span>
      <Link to={lessonPath(course.id, moved.now)}>{t('ix.movedGo', { was: moved.was })}</Link>
    </p>
  );
}

/** Step 1 Watch: a lesson's own video (served by nm7), only when its data has one. */
function VideoPart({ lesson, t, onEnded }) {
  const v = lesson.video;
  return (
    <section className="mcard cx-video" aria-labelledby="cx-video-h" data-testid="cx-video">
      <h2 className="mcard-title" id="cx-video-h">{v.title || t('cx.video')}</h2>
      <video className="cx-video-el" controls preload="metadata" src={v.src} poster={v.poster || undefined} onEnded={onEnded}>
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

/** The lesson's saved steps, quiz and assignment results and note (app/lessons/steps.py). Never fails: without it the
 *  lesson still works from what this browser knows. */
function useLessonState(id) {
  const [st, setSt] = useState({ loading: true, steps: [], quiz: null, assignment: null, note: null });
  useEffect(() => {
    let on = true;
    loadLessonState(id).then((r) => on && setSt({ loading: false, steps: r?.steps || [], quiz: r?.quiz || null, assignment: r?.assignment || null, note: r?.note || null }),
      () => on && setSt((s) => ({ ...s, loading: false })));
    return () => { on = false; };
  }, [id]);
  return [st, setSt];
}

/** The part a link asked for (?part=, from the playlist on another lesson's page), when this lesson has it. */
function askedPart(search, has) {
  const k = new URLSearchParams(search || '').get('part');
  return k && (CHAPTER_PARTS.includes(k) || has(k)) ? k : null;
}

function Lesson({ lesson, extras, course, fsHost }) {
  const t = useStepT();
  const location = useLocation();
  const toast = useToast();
  const states = useMemo(() => playerOf(lesson).states(lesson), [lesson]);
  const [p, dispatch] = useReducer(useMemo(() => playerReducer(lesson), [lesson]), undefined, initPlayer);
  const marks = useMemo(() => getMarks(lesson.id), [lesson.id]);
  const [saved, setSaved] = useLessonState(lesson.id);
  const [local, setLocal] = useState({}); // steps done on this visit, once the server has them
  const [tried, setTried] = useState(marks.tried);
  const tries = useRef(marks.tries || 0);
  const [save, setSave] = useState({ state: 'idle' }); // idle | saving | saved { points } | failed { msg }
  const progress = useLessons();
  const coding = useCoding();
  const excel = useExcel(lesson.course === 'excel'); // Excel lessons: Practise is Excel tasks (lib/excel/store.js)
  const api = useApiPractice(lesson.scene === 'web'); // How the web works and APIs: its Practise is API practice tasks
  const gitTasks = useGitTasks(lesson.course === 'git'); // Git and GitHub basics: its Practise is Git tasks in the practice terminal
  const aptSolved = useAptSolved(lesson.scene === 'apt' || lesson.scene === 'ai' ? lesson.practice : null); // Aptitude, AI basics: Placement aptitude answers
  const [solvedNow, setSolvedNow] = useState([]); // PR L7: problems solved inside the lesson on this visit
  const solvedList = [...((lesson.course === 'git' ? gitTasks.solved : lesson.course === 'excel' ? excel.solved : lesson.scene === 'web' ? api.solved : lesson.scene === 'apt' || lesson.scene === 'ai' ? aptSolved : coding.solved) || []), ...solvedNow];
  const solvedHere = (lesson.practice || []).filter((id) => solvedList.includes(id)); // a DSA course lesson keeps its problems in course mode
  const [grandPassed, setGrandPassed] = useState(false); // PR L7: the chapter's grand assignment passed on this page
  const onPracticeSolved = useCallback((id) => setSolvedNow((l) => (l.includes(id) ? l : [...l, id])), []);
  const wasDone = !!progress.done[lesson.id]; // complete before (also before the 6 steps): stays complete
  const applicable = applicableSteps(lesson, extras);
  const done0 = stepsDone({ lesson, p, saved: saved.steps, marks, tried, solvedHere: solvedHere.length, practiceTotal: (lesson.practice || []).length, local });
  // a lesson completed under the old rule had Step through and Practise (and its video) done
  const done = wasDone ? { ...done0, watch: true, understand: true, practise: true } : done0;
  const allDone = lessonComplete(applicable, done);
  const complete = wasDone || save.state === 'saved';
  // where the lesson opens: the first step not done; back from a practice problem (Try it done before), Practise
  const startAt = (d) => {
    const first = firstStep(lesson, extras, d);
    return marks.tried && (!d.practise || (first === 'understand' && d.understand)) ? 'practise' : first;
  };
  const asked = askedPart(location.search, (k) => applicable.includes(k));
  const [part, setPart] = useState(() => asked || startAt(done0));
  const bar = stepBar({ lesson, extras, part, done });
  const steps = barSteps(lesson, extras); // the 6 steps, after Topic and Intro where the lesson has them (PR L6-SQL)
  const count = stepCount(applicable, done);
  const next = nextLesson(course.id, lesson.id);
  const ch = chapterOf(course, lesson.chapter);
  const level = LEVELS.includes(lesson.level) ? lesson.level : 'beginner';
  const head = useRef(null);
  const [plOpen, setPlOpen, phone] = usePlaylistOpen(); // PR L7: the playlist shown or hidden (a slide-in on a phone)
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
      if (k.part !== 'understand') return;
      if (e.key === 'ArrowRight' && canNext(k.p, lesson)) { e.preventDefault(); dispatch({ type: 'next' }); }
      else if (e.key === 'ArrowLeft' && canBack(k.p)) { e.preventDefault(); dispatch({ type: 'back' }); }
    };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [lesson, setFocus]);
  // Recording a step for the account: once per visit. Cheat sheet, Quiz and Assignment count once the server has them
  // (POST /done checks them there); Watch, Understand and Practise are recorded as they happen.
  const sent = useRef({});
  const record = useCallback(async (k, body, { once = true, mark = null } = {}) => {
    if (once && sent.current[k]) return null;
    sent.current[k] = true;
    try {
      const r = await saveStep(lesson.id, k, body, mark);
      if (r?.steps) setSaved((s) => ({ ...s, steps: r.steps, quiz: r.quiz ?? s.quiz, assignment: r.assignment ?? s.assignment }));
      if (r?.steps?.includes(k)) setLocal((l) => (l[k] ? l : { ...l, [k]: true }));
      return r;
    } catch (e) {
      sent.current[k] = false;
      if (e?.code !== 'practice_first') toast?.(t('ls.stepFailed'));
      return null;
    }
  }, [lesson.id]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (watchDone(p, lesson)) { setMark(lesson.id, { watched: true }); if (!saved.steps.includes('understand')) record('understand'); }
  }, [p, lesson]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { if (part === 'cheatsheet' && bar.cheatsheet.open && !saved.steps.includes('cheatsheet')) record('cheatsheet'); }, [part]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { if (done0.practise && !saved.loading && !saved.steps.includes('practise')) record('practise'); }, [done0.practise, saved.loading]); // eslint-disable-line react-hooks/exhaustive-deps
  // PR L6-SQL: the reading steps. Got it on the intro card, "I've read this" on the topic intro: kept in this browser at
  // once (marks.js) and recorded for the account
  const [introOpen, setIntroOpen] = useState(null); // null: the card decides (open until read)
  const introRef = useRef(null);
  const markRead = (k) => {
    setMark(lesson.id, { [k]: true });
    setLocal((l) => (l[k] ? l : { ...l, [k]: true }));
    if (!saved.steps.includes(k)) record(k);
  };
  const watchedVideo = () => { if (bar.watch.open && !saved.steps.includes('watch')) record('watch'); };
  // once the account's steps arrive: open on the first step not done, unless a step was already picked
  const picked = useRef(!!asked);
  useEffect(() => {
    if (!saved.loading && !picked.current) setPart(startAt(done));
  }, [saved.loading]); // eslint-disable-line react-hooks/exhaustive-deps
  const go = (k) => {
    if (!CHAPTER_PARTS.includes(k) && !bar[k]?.open) return;
    picked.current = true;
    if (part === 'watch' && k !== 'watch') watchedVideo();
    setPart(k);
    // the intro card sits above the step bar: Intro opens it there and scrolls to it
    if (k === 'intro' && !v2) { setIntroOpen(true); (introRef.current || head.current)?.scrollIntoView?.({ block: 'start', behavior: reducedMotion() ? 'auto' : 'smooth' }); return; }
    if (!v2) head.current?.scrollIntoView?.({ block: 'start', behavior: reducedMotion() ? 'auto' : 'smooth' });
  };
  // Mark as done (the playlist's bar): the parts you read or watch
  const markDone = (k) => {
    if (k === 'topic' || k === 'intro') { markRead(k); if (k === 'intro') setIntroOpen(false); return; }
    if (k === 'understand') setMark(lesson.id, { watched: true });
    setLocal((l) => (l[k] ? l : { ...l, [k]: true }));
    if (!saved.steps.includes(k)) record(k);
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
      setSave({ state: 'failed', msg: e?.code === 'practice_first' ? t('cx.practiseFirst') : e?.code === 'steps_first' ? t('ls.allSteps') : t('cx.saveFailed') });
    }
  }, [lesson.id]); // eslint-disable-line react-hooks/exhaustive-deps
  // the lesson completes once every step it has is done (lib/lessons/steps.js)
  useEffect(() => {
    if (!wasDone && !progress.loading && allDone && save.state === 'idle') finish();
  }, [wasDone, progress.loading, allDone, save.state, finish]);
  const prev = prevStep(part, lesson, extras);
  const after = nextStep(part, lesson, extras);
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
  // the save line and the completion box: under the step that completed the lesson, or the last step
  const finishEl = (
    <>
      {save.state === 'saving' && <p className="small muted" role="status">{t('cx.saving')}</p>}
      {save.state === 'failed' && (
        <p className="cx-feedback cx-feedback-wrong" role="alert" data-testid="cx-save-failed">
          <span>{save.msg}</span>
          <button type="button" className="btn btn-outline" onClick={finish}>{t('cx.retry')}</button>
        </p>
      )}
      {complete && (save.state === 'saved' || !after) && <Complete t={t} points={shownPoints} next={next} course={course} />}
    </>
  );
  const practiseEl = (
    <>
      <p className="small muted ls-practise-sub" data-testid="ls-practise-sub">{t('cx.try')}: {t(trySub(lesson))}. {t('cx.practise')}: {t(problemsSub(lesson))}.</p>
      {tryEl}
      <Wait h={320}><InCoursePractise lesson={lesson} t={t} solved={solvedList} onSolved={onPracticeSolved} /></Wait>
    </>
  );
  const soonEl = (k) => (
    <section className="mcard mcard-tight ls-soon" role="status" data-testid={`ls-soon-${k}`}>
      <strong>{t(PART_NAME[k])}</strong>
      <span className="small muted">{t(bar[k].missing === 'novideo' ? 'ls.novideoWhy' : 'ls.soonWhy')}</span>
    </section>
  );
  const partBody = (k) => {
    if (CHAPTER_PARTS.includes(k)) return <Wait h={320}><ChapterPart part={k} course={course} lesson={lesson} t={t} onDone={(r) => { if (r?.grand) setGrandPassed(true); progress.reload?.(); }} /></Wait>;
    if (!bar[k].open) return soonEl(k);
    if (k === 'topic') return <Wait h={480}><TopicIntroPart intro={extras.topicIntro} course={course} lesson={lesson} t={t} onStart={() => { markRead('topic'); go(after || 'understand'); }} /></Wait>;
    if (k === 'intro') return v2 ? introCard(true) : <p className="small muted" data-testid="ix-above">{t('ix.above')}</p>;
    if (k === 'watch') return <VideoPart lesson={lesson} t={t} onEnded={watchedVideo} />;
    if (k === 'cheatsheet') return <Wait h={320}><CheatSheet lesson={lesson} course={course} sheet={extras.cheatSheet} t={t} /></Wait>;
    if (k === 'quiz') {
      const mark = (answers) => { const results = extras.quiz.map((it, n) => answers[n] === it.answer); return { right: results.filter(Boolean).length, total: results.length, results }; };
      return <Wait h={280}><LessonQuiz quiz={extras.quiz} t={t} attempts={saved.quiz?.attempts} done={!!done.quiz} onFinished={(answers) => record('quiz', { answers }, { once: false, mark: mark(answers) })} /></Wait>;
    }
    if (k === 'practise') return practiseEl;
    if (k === 'assignment') {
      return (
        <Wait h={320}>
          <Assignment lesson={lesson} task={extras.assignment} t={t} passed={done.assignment} lastResults={saved.assignment?.results}
            onChecked={(results) => record('assignment', { results }, { once: false })} />
        </Wait>
      );
    }
    return null;
  };
  const introCard = (inV2) => extras?.lessonIntro && (
    <Wait h={inV2 ? 240 : 64}>
      <LessonIntroCard intro={extras.lessonIntro} course={course.id} read={!!done.intro} t={t}
        open={inV2 ? true : introOpen ?? !done.intro} onToggle={inV2 ? undefined : setIntroOpen}
        onRead={() => { markRead('intro'); setIntroOpen(false); if (part === 'intro') go(after || 'understand'); }} />
    </Wait>
  );
  const notesEl = !saved.loading && <Wait h={0}><LessonNotes lessonId={lesson.id} note={saved.note} t={t} onSaved={(note) => setSaved((s) => ({ ...s, note }))} /></Wait>;
  const partName = (k) => (CHAPTER_NAME[k] || t(PART_NAME[k]));
  if (v2) {
    return (
      <Suspense fallback={<div className="cx-fs2" aria-busy="true" />}>
        <LessonFullV2 t={t} lesson={lesson} course={course} states={states} p={p} dispatch={dispatch} uid={uid}
          parts={steps} part={part} bar={bar} go={go} partName={partName} next={next} prevPart={prev} nextPart={after}
          focus={focus} setFocus={setFocus} full={screen.full} onExit={exitV2} useWatch={useWatchParts}
          watched={watchDone(p, lesson)} missingName={(k) => t(partSub(k, bar[k].missing))}
          partEl={part === 'understand' ? null : <>{partBody(part)}{finishEl}{notesEl}</>} />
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
            {!focus && (
              <button type="button" className="btn btn-outline cx-tool" aria-pressed={plOpen} aria-expanded={plOpen} onClick={() => setPlOpen(!plOpen)} data-testid="ls-pl-toggle">
                <IcPanelLeft size={16} /><span>Lessons</span>
              </button>
            )}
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
      {extras?.lessonIntro && <div ref={introRef} className="ix-card-slot">{introCard(false)}</div>}
      <PlaygroundTabs pg={pg} t={t} />
      <div className="ls-shell" data-pl={plOpen && !focus ? 'open' : 'closed'}>
      {!focus && (
        <Suspense fallback={plOpen && !phone ? <div className="ls-pl ls-pl-wait" aria-busy="true" /> : null}>
          <LessonPlaylist course={course} lesson={lesson} extras={extras} done={done} complete={complete} part={part} go={go} progress={progress} grandPassed={grandPassed}
            open={plOpen} phone={phone} onClose={() => setPlOpen(false)} />
        </Suspense>
      )}
      <div className="cx-layout" data-pg={pg.mode}>
        <div className="cx-main stack g16" {...lessonPane(pg)}>
          {part === 'understand' && (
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
          {part !== 'understand' && partBody(part)}
          {finishEl}
          <Suspense fallback={<div className="cx-controls cx-stepnav" style={{ minHeight: 44 }} aria-busy="true" />}>
            <PlaylistNav course={course} lesson={lesson} extras={extras} done={done} complete={complete} part={part} go={go} progress={progress} grandPassed={grandPassed} onMark={markDone} />
          </Suspense>
          {!complete && <p className="xs muted" data-testid="ls-count">{t('ls.stepsDone', { d: count.done, n: count.total })}. {t('ls.allSteps')}</p>}
          {notesEl}
        </div>
        <PlaygroundSide pg={pg} lesson={lesson} t={t} />
        <LessonInfoPanel info={info} t={t}>
          <LessonSide course={course} lesson={lesson} done={progress.done} stepsDone={count.done} stepsTotal={count.total} quizzes={progress.quizzes} t={t} />
        </LessonInfoPanel>
      </div>
      </div>
    </div>
  );
}
