// nm7 Courses: one lesson (/me/courses/:course/:lesson), about 5 minutes. The top bar: 1 Watch, 2 Guess, 3 Try it,
// 4 Practise.
// Watch: 4 to 7 animated steps (lib/lessons/engine.js plays them, lib/lessons/player.js decides what may happen):
// Back, Next, step chips (only reached steps are clickable), Play all, Replay step, Start again. Each step plays only
// its new part; earlier parts are shown at their end state. Each step has a label: Concept, Result, Your guess or
// Trap. A Guess step blocks Next until it is answered and says right or wrong. prefers-reduced-motion shows the same
// steps without movement.
// Try it (once Watch is done): a tiny query in the SQL practice editor and runner (TryIt.jsx), checked against the
// expected rows, with a hint for the common mistake. Right finishes the lesson: 5 points once (backend
// app/lessons/router.py), an activity for the streak and the grid.
// Practise: 3 existing nm7 SQL problems on the topic.
import { useCallback, useEffect, useMemo, useReducer, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { IcArrowLeft, IcArrowRight, IcCheck, IcCheckCircle, IcLock, IcPause, IcPlay, IcRefresh, IcUndo, IcX } from '../../../components/icons';
import { useToast } from '../../../components/ui';
import { LABELS, buildStates, framesOf } from '../../../lib/lessons/engine';
import { PAUSE_MS, afterPlay, canBack, canNext, chips, initPlayer, playerReducer, topBar, verdict, watchDone } from '../../../lib/lessons/player';
import { coursePath, courseById, lessonPath, loadLesson, nextLesson, withOverrides } from '../../../lib/lessons';
import { finishLesson, loadOverrides, useLessons } from '../../../lib/lessons/store';
import { useCourseT } from '../../../lib/lessons/strings';
import Scene from './Scene';
import TryIt from './TryIt';
import Practise from './Practise';
import '../../../styles/courses.css';

const reducedMotion = () => typeof window !== 'undefined' && !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;

/** Plays the frames of the step on screen; tells `onEnd` when a step (or a Guess reveal) has finished playing. */
function useStepPlayer(lesson, states, p, onEnd) {
  const [view, setView] = useState(() => ({ s: states[0].before, fx: {} }));
  const [playing, setPlaying] = useState(false);
  const timer = useRef(null);
  const end = useRef(onEnd);
  end.current = onEnd;
  const play = useCallback((from, actions, target) => {
    clearTimeout(timer.current);
    const frames = reducedMotion() ? [] : framesOf(from, actions);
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
    play(st.before, [...(step.actions || []), ...(answeredHere ? step.reveal || [] : [])], answeredHere ? st.end : st.pre);
    return () => clearTimeout(timer.current);
  }, [p.run]); // eslint-disable-line react-hooks/exhaustive-deps
  // a Guess answered: play its reveal
  const seen = useRef({ step: p.step, answered: answeredHere });
  useEffect(() => {
    const was = seen.current;
    seen.current = { step: p.step, answered: answeredHere };
    if (was.step === p.step && !was.answered && answeredHere) play(states[p.step].pre, step.reveal || [], states[p.step].end);
  }, [answeredHere, p.step]); // eslint-disable-line react-hooks/exhaustive-deps
  return { view, playing };
}

function Watch({ lesson, states, p, dispatch, t }) {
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
  return (
    <section className="mcard cx-watch" aria-labelledby="cx-step-title">
      <div className="cx-step-head">
        <span className={`cx-label cx-label-${step.label}`} data-testid="cx-label">{LABELS[step.label]}</span>
        <span className="small muted">{t('cx.step', { n: p.step + 1, m: n })}</span>
      </div>
      <h2 className="cx-step-title" id="cx-step-title">{step.title}</h2>
      <p className="cx-narration" aria-live="polite" data-testid="cx-text">{step.text}</p>
      <Scene lesson={lesson} state={view.s} fx={view.fx} />
      {g && (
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
      )}
      <div className="cx-controls">
        <button type="button" className="btn btn-outline" onClick={() => dispatch({ type: 'back' })} disabled={!canBack(p)} data-testid="cx-back"><IcArrowLeft size={16} />{t('cx.back')}</button>
        <button type="button" className="btn btn-ghost" onClick={() => dispatch({ type: 'replay' })} data-testid="cx-replay"><IcRefresh size={16} />{t('cx.replay')}</button>
        {p.auto
          ? <button type="button" className="btn btn-ghost" onClick={() => dispatch({ type: 'stop' })} data-testid="cx-pause"><IcPause size={16} />{t('cx.pause')}</button>
          : <button type="button" className="btn btn-ghost" onClick={() => dispatch({ type: 'playAll' })} data-testid="cx-playall"><IcPlay size={16} />{t('cx.playAll')}</button>}
        <button type="button" className="btn btn-ghost" onClick={() => dispatch({ type: 'restart' })} data-testid="cx-restart"><IcUndo size={16} />{t('cx.again')}</button>
        <button type="button" className="btn btn-ink cx-next" onClick={() => dispatch({ type: 'next' })} disabled={!canNext(p, lesson)} data-testid="cx-next">{t('cx.nextStep')}<IcArrowRight size={16} /></button>
      </div>
      {g && !v && <p className="xs muted cx-wait" data-testid="cx-wait">{t('cx.answerFirst')}</p>}
      <ol className="cx-chips" aria-label="Steps">
        {chips(p, lesson).map((c) => (
          <li key={c.n}>
            <button type="button" className="cx-chip" data-state={c.state} aria-current={c.state === 'now' ? 'step' : undefined} disabled={!c.clickable} onClick={() => dispatch({ type: 'go', to: c.n - 1 })} data-testid={`cx-chip-${c.n}`}>
              <span className="cx-chip-n">{c.state === 'locked' ? <IcLock size={12} label="Not reached yet" /> : c.n}</span>
              <span className="cx-chip-l">{LABELS[c.label]}</span>
            </button>
          </li>
        ))}
      </ol>
    </section>
  );
}

const PARTS = [['watch', 'cx.watch'], ['guess', 'cx.guess'], ['try', 'cx.try'], ['practise', 'cx.practise']];

export default function LessonPage() {
  const { course: courseId, lesson: lessonId } = useParams();
  const course = courseById(courseId);
  const [lesson, setLesson] = useState(undefined);
  useEffect(() => {
    let on = true;
    setLesson(undefined);
    Promise.all([loadLesson(courseId, lessonId), loadOverrides()]).then(([l]) => on && setLesson(withOverrides(l)), () => on && setLesson(null)); // K3: hidden or edited by Admin
    return () => { on = false; };
  }, [courseId, lessonId]);
  if (lesson === undefined) return <p className="muted" role="status">Loading the lesson...</p>;
  if (!lesson || !course) {
    return (
      <div className="stack g12">
        <Link className="px-back" to="/me/courses"><IcArrowLeft size={16} />Courses</Link>
        <p className="mcard mcard-tight" role="alert">This lesson isn't here yet.</p>
      </div>
    );
  }
  return <Lesson key={lesson.id} lesson={lesson} course={course} />;
}

function Lesson({ lesson, course }) {
  const t = useCourseT();
  const toast = useToast();
  const states = useMemo(() => buildStates(lesson), [lesson]);
  const [p, dispatch] = useReducer(useMemo(() => playerReducer(lesson), [lesson]), undefined, initPlayer);
  const [part, setPart] = useState('watch');
  const [solved, setSolved] = useState(false);
  const progress = useLessons();
  const wasDone = !!progress.done[lesson.id];
  const done = watchDone(p, lesson);
  const bar = topBar({ p, lesson, part, tried: solved || wasDone });
  const next = nextLesson(course.id, lesson.id);
  const head = useRef(null);
  const go = (k) => {
    if (k === 'guess') { const g = lesson.steps.findIndex((s) => s.guess); setPart('watch'); if (g >= 0 && g <= p.reached) dispatch({ type: 'go', to: g }); return; }
    setPart(k);
    head.current?.scrollIntoView?.({ block: 'start', behavior: reducedMotion() ? 'auto' : 'smooth' });
  };
  const open = (k) => k === 'watch' || k === 'guess' || done || wasDone;
  const onSolved = useCallback(async (tries) => {
    setSolved(true);
    try {
      const r = await finishLesson(lesson.id, tries);
      if (r?.points) toast?.(`Lesson done. ${t('cx.points', { n: r.points })}`);
      progress.reload();
    } catch { toast?.('Your answer is right, but the lesson could not be saved. Check your connection.'); }
  }, [lesson.id]); // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <div className="stack g16 cx-page" ref={head}>
      <Link className="px-back" to={coursePath(course.id)}><IcArrowLeft size={16} />{course.title}</Link>
      <header className="cx-lesson-head">
        <span className="mkicker">Chapter {lesson.chapter} · Lesson {lesson.n} · {lesson.minutes} min</span>
        <h1 className="display me-h1 cx-h1">{lesson.title}</h1>
        <p className="small muted cx-goal">{lesson.goal}</p>
      </header>
      <nav className="cx-topbar" aria-label="Lesson parts">
        <ol>
          {PARTS.map(([k, label], i) => (
            <li key={k}>
              <button type="button" data-state={bar[k]} aria-current={bar[k] === 'now' ? 'step' : undefined} disabled={!open(k)} onClick={() => go(k)} data-testid={`cx-part-${k}`}>
                <span className="cx-part-n">{bar[k] === 'done' ? <IcCheck size={14} label="Done" /> : i + 1}</span>{t(label)}
              </button>
            </li>
          ))}
        </ol>
      </nav>
      {part === 'watch' && (
        <>
          <Watch lesson={lesson} states={states} p={p} dispatch={dispatch} t={t} />
          {done && (
            <section className="mcard mcard-accent cx-recap" data-testid="cx-recap">
              <h2 className="mcard-title">{t('cx.recap')}</h2>
              <ul>{lesson.recap.map((r) => <li key={r}><IcCheckCircle size={16} /><span>{r}</span></li>)}</ul>
              <button type="button" className="btn btn-ink cx-self" onClick={() => go('try')} data-testid="cx-to-try">{t('cx.toTry')}<IcArrowRight size={16} /></button>
            </section>
          )}
        </>
      )}
      {part === 'try' && <TryIt lesson={lesson} t={t} onSolved={onSolved} solved={solved || wasDone} onNext={() => go('practise')} />}
      {part === 'practise' && <Practise lesson={lesson} t={t} next={next} course={course} lessonPath={lessonPath} />}
    </div>
  );
}
