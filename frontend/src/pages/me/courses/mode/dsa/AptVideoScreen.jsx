// Aptitude course (PR APT-L), screen a) Video. A lesson: its uploaded video (Admin -> Courses -> Aptitude -> Videos)
// with the step-through beside it; until a video is uploaded, the step-through in its place: each step played on the
// Aptitude scenes (lib/lessons/apt: the scene drawn from the lesson data, the Work done tracker, the Shortcut vs long
// way panel), its plain words, the guess, and the new words (Telugu first; a lesson of the first course lists its words
// in English). A long-format lesson (3.2) also shows its intro card. Marked complete from the bottom bar.
import { useEffect, useRef, useState } from 'react';
import { hasVideo } from '../../../../../lib/lessons/player';
import { APT_PLAYER, aptStates } from '../../../../../lib/lessons/apt';
import { useCourseT } from '../../../../../lib/lessons/strings';
import { kitOf } from '../../../../../lib/dsacourse/kits';
import AptScene from '../../apt/AptScene';
import VideoScreen from '../VideoScreen';
import { NewWords } from './DsaReadingScreen';
import { Soon } from './shared';
import '../../../../../styles/courses.css';

const reducedMotion = () => typeof window !== 'undefined' && !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
const LABEL = { concept: 'Concept', result: 'Result', guess: 'Guess', mistake: 'Common mistake' };

/** Plays a step's views one after another (none with reduced motion). */
function usePlay(frames, end, runKey) {
  const [frame, setFrame] = useState(end);
  const timer = useRef(null);
  useEffect(() => {
    clearTimeout(timer.current);
    const list = reducedMotion() ? [] : frames || [];
    if (list.length < 2) { setFrame(end); return undefined; }
    let i = 0;
    const tick = () => {
      if (i >= list.length) { setFrame(end); return; }
      const f = list[i]; i += 1;
      setFrame(f.s);
      timer.current = setTimeout(tick, f.ms);
    };
    tick();
    return () => clearTimeout(timer.current);
  }, [runKey]); // eslint-disable-line react-hooks/exhaustive-deps
  return frame;
}

function IntroCard({ intro }) {
  if (!intro) return null;
  return (
    <div className="cm-callout" data-testid="apt-intro">
      <b>{intro.name}</b>
      <p>{intro.definition}</p>
      <p className="cm-mut cm-small">{intro.example}</p>
      <p className="cm-small"><b>Used in: </b>{intro.usedIn}</p>
    </div>
  );
}

/** A lesson of the first course: its words in English ({ word, means }). */
function OldWords({ words }) {
  if (!words?.length) return null;
  return (
    <div className="cm-callout cm-words" data-testid="apt-oldwords">
      <b>New words</b>
      <dl className="cm-words-list">{words.map((w) => <div key={w.word} className="cm-word"><dt>{w.word}</dt><dd>{w.means}</dd></div>)}</dl>
    </div>
  );
}

/** The lesson's steps on the Aptitude scenes, one at a time. */
export function AptStepThrough({ lesson, intro }) {
  const t = useCourseT();
  const states = aptStates(lesson);
  const [k, setK] = useState(0);
  const [picked, setPicked] = useState({});
  const [run, setRun] = useState(0);
  const step = lesson.steps[k];
  const answered = picked[k] !== undefined;
  const frames = answered ? APT_PLAYER.reveal(states[k].pre, step) : APT_PLAYER.frames(states[k].before, step, false);
  const frame = usePlay(frames, answered ? states[k].end : states[k].pre, `${k}:${answered}:${run}`);
  const go = (n) => { setK(n); setRun((r) => r + 1); };
  const g = step.guess;
  const last = k === lesson.steps.length - 1;
  const words = lesson.words ? <NewWords words={lesson.words} testid="apt-words" /> : <OldWords words={lesson.newWords} />;
  return (
    <div className="dx-through" data-testid="dx-through">
      {k === 0 && <IntroCard intro={intro} />}
      {k === 0 && words}
      <div className="cx-step-head">
        <span className="cx-label" data-testid="dx-stage">{LABEL[step.label] || ''}</span>
        <span className="small muted">Step {k + 1} of {lesson.steps.length}</span>
      </div>
      <h2 className="cx-step-title">{step.title}</h2>
      <p className="cx-narration" aria-live="polite" data-testid="cx-text">{step.text}</p>
      {step.where?.length > 0
        ? <div className="cm-callout" data-testid="apt-where"><b>Where it is used</b><ul className="cm-read-list">{step.where.map((w) => <li key={w}>{w}</li>)}</ul></div>
        : <AptScene frame={frame} step={step} t={t} />}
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
      {last && lesson.keyPoints?.length > 0 && <ul className="cm-read-list" data-testid="apt-keypoints">{lesson.keyPoints.map((x) => <li key={x}>{x}</li>)}</ul>}
    </div>
  );
}

export default function AptVideoScreen(props) {
  const { item, lr, course } = props;
  const kit = kitOf(course?.id);
  const lesson = lr?.data?.lesson;
  const uploaded = hasVideo(lesson);
  const setWatchLive = lr?.setWatchLive;
  const ready = lr?.data !== undefined;
  useEffect(() => {
    if (ready && !uploaded) setWatchLive?.({ key: item.key, has: false, pct: 100, complete: () => {} });
  }, [ready, uploaded, item.key, setWatchLive]);
  if (!ready) return <div className="cm-wait" aria-busy="true" />;
  if (!lesson) return <Soon>This lesson is coming soon.</Soon>;
  const intro = lr.data?.course?.intro || null;
  if (!uploaded) return <div className="cm-card cm-read-wide" data-testid="cm-video-screen"><AptStepThrough lesson={lesson} intro={intro} /></div>;
  const points = (lesson.steps || []).map((s) => s.title);
  return <VideoScreen {...props} brand={kit.brand} points={points} sideLabel="steps" side={<div className="cm-panel dx-vcode"><AptStepThrough lesson={lesson} intro={intro} /></div>} />;
}
