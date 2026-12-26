// Excel course (slug excel, PR EXCEL-L), screen a) Video. Start here is the DSA screens' (DsaVideoScreen). A lesson:
// its uploaded video (Admin -> Courses -> Excel -> Videos) with the step-through beside it; until a video is uploaded,
// the step-through in its place: each step played on nm7's own sheet (the stored snapshots of the Excel lessons,
// lib/excel/play.js: the formula bar with coloured references, arrows, marks and "How Excel works it out"), its plain
// words, the guess, and, on an upgraded lesson, the intro card above and the new words (Telugu first) at the end.
// Marked complete from the bottom bar, as every course.
import { useEffect, useRef, useState } from 'react';
import { hasVideo } from '../../../../../lib/lessons/player';
import { xlStates } from '../../../../../lib/excel/play';
import { useCourseT } from '../../../../../lib/lessons/strings';
import { kitOf } from '../../../../../lib/dsacourse/kits';
import ExcelScene from '../../ExcelScene';
import VideoScreen from '../VideoScreen';
import DsaVideoScreen from './DsaVideoScreen';
import { NewWords } from './DsaReadingScreen';
import { Soon } from './shared';
import '../../../../../styles/courses.css';

const reducedMotion = () => typeof window !== 'undefined' && !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
const LABEL = { concept: 'Concept', result: 'Result', guess: 'Guess', mistake: 'Common mistake' };

/** Plays a step's snapshots one after another (each with its own time; none with reduced motion). */
function usePlay(snaps, end, runKey) {
  const [frame, setFrame] = useState(end);
  const timer = useRef(null);
  useEffect(() => {
    clearTimeout(timer.current);
    const list = reducedMotion() ? [] : snaps || [];
    if (!list.length) { setFrame(end); return undefined; }
    let i = 0;
    const tick = () => {
      if (i >= list.length) { setFrame(end); return; }
      const f = list[i]; i += 1;
      setFrame(f);
      timer.current = setTimeout(tick, f.ms || 800);
    };
    tick();
    return () => clearTimeout(timer.current);
  }, [runKey]); // eslint-disable-line react-hooks/exhaustive-deps
  return frame;
}

/** The lesson intro card of an upgraded lesson: what it is, an everyday example, where it is used. */
function IntroCard({ intro }) {
  if (!intro) return null;
  return (
    <div className="cm-callout" data-testid="xl-intro">
      <b>{intro.name}</b>
      <p>{intro.definition}</p>
      <p className="cm-mut cm-small">{intro.example}</p>
      <p className="cm-small"><b>Used in: </b>{intro.usedIn}</p>
    </div>
  );
}

/** The lesson's steps on the live sheet, one at a time. */
export function XlStepThrough({ lesson, intro }) {
  const t = useCourseT();
  const states = xlStates(lesson);
  const [k, setK] = useState(0);
  const [picked, setPicked] = useState({});
  const [run, setRun] = useState(0);
  const step = lesson.steps[k];
  const answered = picked[k] !== undefined;
  const snaps = answered ? step.revealFrames : step.frames;
  const frame = usePlay(snaps, answered ? states[k].end : states[k].pre, `${k}:${answered}:${run}`);
  const go = (n) => { setK(n); setRun((r) => r + 1); };
  const g = step.guess;
  const last = k === lesson.steps.length - 1;
  return (
    <div className="dx-through" data-testid="dx-through">
      <IntroCard intro={intro} />
      <div className="cx-step-head">
        <span className="cx-label" data-testid="dx-stage">{LABEL[step.label] || ''}</span>
        <span className="small muted">Step {k + 1} of {lesson.steps.length}</span>
      </div>
      <h2 className="cx-step-title">{step.title}</h2>
      <p className="cx-narration" aria-live="polite" data-testid="cx-text">{step.text}</p>
      <ExcelScene lesson={lesson} frame={frame} t={t} />
      {step.where?.length > 0 && (
        <div className="cm-callout" data-testid="xl-where"><b>Where it is used</b><ul className="cm-read-list">{step.where.map((w) => <li key={w}>{w}</li>)}</ul></div>
      )}
      {g && (
        <div className="cx-guess" data-testid="cx-guess">
          <strong className="cx-guess-q">{g.question}</strong>
          <div className="cx-options" role="group" aria-label={g.question}>
            {g.options.map((o, j) => (
              <button key={o} type="button" className="cx-option" disabled={answered} aria-pressed={picked[k] === j}
                data-state={answered ? (j === g.answer ? 'right' : picked[k] === j ? 'wrong' : undefined) : undefined}
                onClick={() => { setPicked((p) => ({ ...p, [k]: j })); setRun((r) => r + 1); }} data-testid={`cx-opt-${j}`}>{o}</button>
            ))}
          </div>
          {answered && <p className="small" data-testid="cx-guess-why">{picked[k] === g.answer ? g.right : g.wrong}</p>}
        </div>
      )}
      <div className="cm-mcq-actions">
        <button type="button" className="cm-btn" onClick={() => go(k - 1)} disabled={k === 0} data-testid="dx-back">Back</button>
        <button type="button" className="cm-btn" onClick={() => setRun((r) => r + 1)} data-testid="dx-replay">Replay</button>
        <button type="button" className="cm-btn cm-btn-p" onClick={() => go(k + 1)} disabled={last || (!!g && !answered)} data-testid="dx-next">Next step</button>
      </div>
      {last && <NewWords words={lesson.words} testid="dx-words" />}
      {last && lesson.keyPoints?.length > 0 && <ul className="cm-read-list" data-testid="xl-keypoints">{lesson.keyPoints.map((x) => <li key={x}>{x}</li>)}</ul>}
    </div>
  );
}

export default function XlVideoScreen(props) {
  const { item, lr, course } = props;
  const kit = kitOf(course?.id);
  const isStart = item.kind === 'start';
  const lesson = isStart ? null : lr?.data?.lesson;
  const uploaded = hasVideo(lesson);
  const setWatchLive = lr?.setWatchLive;
  const ready = !isStart && lr?.data !== undefined;
  useEffect(() => {
    if (ready && !uploaded) setWatchLive?.({ key: item.key, has: false, pct: 100, complete: () => {} });
  }, [ready, uploaded, item.key, setWatchLive]);
  if (isStart) return <DsaVideoScreen {...props} />;
  if (!ready) return <div className="cm-wait" aria-busy="true" />;
  if (!lesson) return <Soon>This lesson is coming soon.</Soon>;
  const intro = lr.data?.course?.intro || null;
  if (!uploaded) return <div className="cm-card cm-read-wide" data-testid="cm-video-screen"><XlStepThrough lesson={lesson} intro={intro} /></div>;
  const points = (lesson.steps || []).map((s) => s.title);
  return <VideoScreen {...props} brand={kit.brand} points={points} sideLabel="sheet" side={<div className="cm-panel dx-vcode"><XlStepThrough lesson={lesson} intro={intro} /></div>} />;
}
