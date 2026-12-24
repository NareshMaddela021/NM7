// DSA course mode (PLAN DSA-BEGINNER), screen a) Video. The videos are language-neutral: they show the idea only, in
// plain steps and pictures, never real code. The code is in its own panel, in the language the student picked.
//   Start here     the uploaded video (Admin -> Courses -> DSA -> Lesson videos) with its points; until then the points
//                  in full ("In this video"). How to learn (a file with sections): its video at the top and its text
//                  under it; until a video is uploaded, the text alone.
//   a lesson       its uploaded video with the code panel beside it (the shared player, VideoScreen.jsx: 90 per cent
//                  watched before Mark as complete); until a video is uploaded, the lesson's step-through in its
//                  place: each step's picture or animation (the old DSA lessons' scenes), its plain words, and the code
//                  panel lighting the line the step runs. Marked complete from the bottom bar, as on SQL.
import { useEffect, useRef, useState } from 'react';
import { hasVideo } from '../../../../../lib/lessons/player';
import { videoOf } from '../../../../../lib/lessons/videos';
import { useStepT } from '../../../../../lib/lessons/stepStrings';
import { dsaStates, FAST_MS, FRAME_MS } from '../../../../../lib/lessons/dsa/play';
import { kitOf } from '../../../../../lib/dsacourse/kits';
import { CodePanel, Stage, Tracker } from '../../DsaScene';
import VideoScreen from '../VideoScreen';
import { Soon, chapterLangs, useItemLang } from './shared';
import { NewWords, StartText } from './DsaReadingScreen';
import '../../../../../styles/courses.css';

const reducedMotion = () => typeof window !== 'undefined' && !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
const STAGE_NAME = { picture: 'Picture', animation: 'Animation', code: 'Code', prompt: 'Prompt', draft: 'Draft', name: 'Name' }; // (prompt: the Prompt engineering course; draft: AI product management)

/** Plays a list of snapshots one after another (none with reduced motion): the frame on screen now. */
function usePlay(snaps, ms, end, runKey) {
  const [frame, setFrame] = useState(end);
  const timer = useRef(null);
  useEffect(() => {
    clearTimeout(timer.current);
    const list = reducedMotion() ? [] : snaps || [];
    if (!list.length) { setFrame(end); return undefined; }
    let i = 0;
    const tick = () => {
      if (i >= list.length) { setFrame(end); return; }
      setFrame(list[i]); i += 1;
      timer.current = setTimeout(tick, ms);
    };
    tick();
    return () => clearTimeout(timer.current);
  }, [runKey]); // eslint-disable-line react-hooks/exhaustive-deps
  return frame;
}

/** The lesson's steps, one at a time: the stage, the words, the guess, the code panel and the tracker. */
export function StepThrough({ lesson, langs }) {
  const t = useStepT();
  const states = dsaStates(lesson);
  const [k, setK] = useState(0);
  const [picked, setPicked] = useState({}); // a guess step's answer: { step: option }
  const [run, setRun] = useState(0);
  const [lang, setLang] = useItemLang(null, null);
  const step = lesson.steps[k];
  const answered = picked[k] !== undefined;
  const snaps = answered ? step.revealFrames : step.frames;
  const frame = usePlay(snaps, step.speed === 'fast' ? FAST_MS : FRAME_MS, answered ? states[k].end : states[k].pre, `${k}:${answered}:${run}`);
  const go = (n) => { setK(n); setRun((r) => r + 1); };
  const g = step.guess;
  const shown = langs.includes(lang) ? lang : langs[0];
  return (
    <div className="dx-through" data-testid="dx-through">
      <div className="cx-step-head">
        <span className="cx-label" data-testid="dx-stage">{STAGE_NAME[step.stage] || ''}</span>
        <span className="small muted">Step {k + 1} of {lesson.steps.length}</span>
      </div>
      <h2 className="cx-step-title">{step.title}</h2>
      <p className="cx-narration" aria-live="polite" data-testid="cx-text">{step.text}</p>
      <div className="cx-scene dx-scene dx-scene-mode" data-scene="dsa" data-testid="cx-scene">
        <Stage frame={frame} />
        <div className="dx-side">
          {lesson.code && <CodePanel lesson={lesson} frame={frame} step={step} lang={shown} onLang={setLang} t={t} only={langs} />}
          {lesson.code && <Tracker frame={frame} t={t} />}
        </div>
      </div>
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
          {answered && <p className="small" data-testid="cx-guess-why">{picked[k] === g.answer ? 'Right. ' : 'Not quite. '}{g.explain || ''}</p>}
        </div>
      )}
      <div className="cm-mcq-actions">
        <button type="button" className="cm-btn" onClick={() => go(k - 1)} disabled={k === 0} data-testid="dx-back">Back</button>
        <button type="button" className="cm-btn" onClick={() => setRun((r) => r + 1)} data-testid="dx-replay">Replay</button>
        <button type="button" className="cm-btn cm-btn-p" onClick={() => go(k + 1)} disabled={k >= lesson.steps.length - 1} data-testid="dx-next">Next step</button>
      </div>
      {(step.stage === 'name' || k === lesson.steps.length - 1) && <NewWords words={lesson.words} testid="dx-words" />}
    </div>
  );
}

/** Start here: the video's points in full, until its video is uploaded. */
function StartPoints({ file }) {
  return (
    <article className="cm-card cm-read" data-testid="cm-start-points">
      <h1>{file.title}</h1>
      {file.placeholder && <p className="cm-mut">{file.placeholder}</p>}
      {(file.inThisVideo || []).map((p) => <section key={p.title}><h2 className="cm-h2">{p.title}</h2><p>{p.text}</p></section>)}
    </article>
  );
}

export default function DsaVideoScreen(props) {
  const { item, lr, vids, order, course } = props;
  const kit = kitOf(course?.id);
  const isStart = item.kind === 'start';
  const [file, setFile] = useState(undefined);
  useEffect(() => { let on = true; if (isStart) kit.load.loadStartItem(item.startId).then((x) => on && setFile(x || null)); return () => { on = false; }; }, [isStart, item.startId, kit]);
  const lesson = isStart ? null : lr?.data?.lesson;
  const uploaded = isStart ? !!videoOf(vids, item.startId) : hasVideo(lesson);
  // without a video, Mark as complete needs no watching (the bottom bar waits for this)
  const setWatchLive = lr?.setWatchLive;
  const ready = isStart ? file !== undefined : lr?.data !== undefined;
  useEffect(() => {
    if (ready && !uploaded) setWatchLive?.({ key: item.key, has: false, pct: 100, complete: () => {} });
  }, [ready, uploaded, item.key, setWatchLive]);
  if (!ready) return <div className="cm-wait" aria-busy="true" />;
  const langs = chapterLangs(order, item.chapter);
  if (isStart) {
    if (!file) return <Soon>This part is coming soon.</Soon>;
    if (file.sections?.length) {
      if (!uploaded) return <StartText file={file} />;
      return <VideoScreen {...props} brand={kit.brand} points={file.sections.map((s) => s.heading)} videoOnly below={<StartText file={file} testid="cm-start-below" />} />;
    }
    if (!uploaded) return <StartPoints file={file} />;
    return <VideoScreen {...props} brand={kit.brand} points={(file.inThisVideo || []).map((p) => p.title)} side={<div className="cm-panel"><StartPoints file={file} /></div>} sideLabel="notes" />;
  }
  if (!lesson) return <Soon>This lesson is coming soon.</Soon>;
  if (!uploaded) return <div className="cm-card cm-read-wide" data-testid="cm-video-screen"><StepThrough lesson={lesson} langs={langs} /></div>;
  const points = (lesson.steps || []).filter((s) => s.stage === 'name' || s.stage === 'picture').map((s) => s.title);
  return <VideoScreen {...props} brand={kit.brand} points={points.length ? points : [lesson.goal].filter(Boolean)} sideLabel="code" side={<div className="cm-panel dx-vcode"><StepThrough lesson={lesson} langs={langs} /></div>} />;
}
