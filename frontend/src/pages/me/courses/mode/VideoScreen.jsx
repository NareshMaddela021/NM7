// SQL course mode (PR CM1), screen a) Video: the video on the left with its controls (play, time, progress, CC, speed,
// full screen), caption language chips (Telugu, English), Slides and Download notes, and "In this video". On the right,
// the SQL playground (ModePlayground: Playground, Notes, Discuss), with a draggable bar between them (Left / Right
// move it, double-click resets; between VIDEO_SPLIT.min and .max per cent). Layout buttons: Video + playground, Video
// only, Full screen (the page's own full screen where the browser has none). The course sidebar hides by itself here
// (CourseMode.jsx). On a phone the video and the playground stack. A lesson's video is the one an admin uploaded
// (Admin -> Courses -> SQL -> Lesson videos, laid over the lesson as lesson.video.src by progress.js loadLessonData);
// until a lesson has one a clean placeholder stands in and the controls wait.
import { useEffect, useRef, useState } from 'react';
import { IcMaximize, IcMinimize, IcPause, IcPlay } from '../../../../components/icons';
import { hasVideo } from '../../../../lib/lessons/player';
import { setupSql } from '../../../../lib/lessons/engine';
import { useStepT } from '../../../../lib/lessons/stepStrings';
import Divider, { clampTo } from '../../practice/problem/Divider';
import { startSql } from '../pg/SqlPlayground';
import ModePlayground from './ModePlayground';
import { loadDatabase } from './sources';
import { timeText } from './items';

export const VIDEO_SPLIT = { min: 35, max: 80, def: 60, step: 2 };
const fitSplit = clampTo(VIDEO_SPLIT.min, VIDEO_SPLIT.max, VIDEO_SPLIT.def);
const PREF = 'nm7-sqlcourse-video'; // { split, layout, cc, captions, speed } in this browser
const readPref = () => { try { return JSON.parse(localStorage.getItem(PREF) || '{}') || {}; } catch { return {}; } };
const savePref = (v) => { try { localStorage.setItem(PREF, JSON.stringify(v)); } catch { /* not remembered */ } };
const SPEEDS = [0.75, 1, 1.25, 1.5, 2];
const CAPTIONS = [['te', 'Telugu'], ['en', 'English']];
const clock = (s) => { const n = Math.max(0, Math.round(s || 0)); return `${Math.floor(n / 60)}:${String(n % 60).padStart(2, '0')}`; };

/** The Start here video: what it covers, and the playground's first query on the College students. */
export const START_VIDEO = {
  points: [
    'What SQL is: the language you use to ask a database for the rows you need',
    'Where it is used: food delivery, banks, train tickets, social media and college results',
    'Why learn it: jobs and placement tests ask for it',
    'Your first query: SELECT name, dept FROM students;',
  ],
  starter: 'SELECT name, dept FROM students;',
  // a few College students until the College database (CM2) is in the app
  setup: "CREATE TABLE students (id INTEGER PRIMARY KEY, name TEXT, dept TEXT, year INTEGER);\nINSERT INTO students VALUES (1, 'Ananya', 'CSE', 2), (2, 'Ravi', 'ECE', 3), (3, 'Meena', 'CSE', 1), (4, 'Arjun', 'MECH', 2), (5, 'Sana', 'IT', 4);",
};

/** The player, as the mock draws it: a black 16:9 box with a white round play button and, at the bottom over a dark
 *  fade, play, time, progress, CC, speed and full screen. A real video plays once the lesson has one; until then the
 *  box says the video is coming and the controls wait. */
function Player({ src, title, minutes, boxRef, onFull, full, cc, onCc, speed, onSpeed }) {
  const v = useRef(null);
  const [playing, setPlaying] = useState(false);
  const [at, setAt] = useState(0);
  const [len, setLen] = useState((minutes || 5) * 60);
  useEffect(() => { if (v.current) v.current.playbackRate = speed; }, [speed]);
  const has = !!src;
  const toggle = () => { const el = v.current; if (!el) return; if (el.paused) el.play?.()?.catch?.(() => {}); else el.pause?.(); };
  const pct = len ? Math.min(100, (at / len) * 100) : 0;
  return (
    <div className="cm-player" ref={boxRef} data-testid="cm-player">
      <div className="cm-video" data-state={has ? 'video' : 'soon'}>
        {has
          ? <video ref={v} src={src} title={title} preload="metadata" onPlay={() => setPlaying(true)} onPause={() => setPlaying(false)} onTimeUpdate={(e) => setAt(e.currentTarget.currentTime)} onLoadedMetadata={(e) => setLen(e.currentTarget.duration || len)} data-testid="cm-video-el" />
          : (
            <div className="cm-video-soon" data-testid="cm-video-soon">
              <span className="cm-bigplay" aria-hidden="true"><svg width="22" height="22" viewBox="0 0 24 24" fill="#5b4bdb"><path d="M8 5v14l11-7z" /></svg></span>
              <span className="cm-cap"><span>Video coming soon. Read the points below and try the query in the playground.</span></span>
            </div>
          )}
        <div className="cm-controls" role="toolbar" aria-label="Video controls">
          <button type="button" className="cm-vb" onClick={toggle} disabled={!has} aria-label={playing ? 'Pause' : 'Play'} data-testid="cm-play">{playing ? <IcPause size={13} /> : <IcPlay size={13} />}</button>
          <span className="cm-time" data-testid="cm-time">{clock(at)} / {clock(len)}</span>
          <span className="cm-vprog"><i style={{ width: `${pct}%` }} />
            <input className="cm-seek" type="range" min={0} max={Math.max(1, Math.round(len))} value={Math.round(at)} disabled={!has} aria-label="Video progress"
              onChange={(e) => { if (v.current) v.current.currentTime = Number(e.target.value); setAt(Number(e.target.value)); }} data-testid="cm-seek" />
          </span>
          <button type="button" className="cm-vb cm-cc" aria-pressed={cc} onClick={onCc} disabled={!has} title="Captions" data-testid="cm-cc">CC</button>
          <button type="button" className="cm-vb" onClick={onSpeed} disabled={!has} title="Speed" aria-label={`Speed ${speed}x`} data-testid="cm-speed">{speed}x</button>
          <button type="button" className="cm-vb" onClick={onFull} aria-label={full ? 'Exit full screen' : 'Full screen'} data-testid="cm-video-full">{full ? <IcMinimize size={13} /> : <IcMaximize size={13} />}</button>
        </div>
      </div>
    </div>
  );
}

export default function VideoScreen({ item, lr, phone }) {
  const t = useStepT();
  const [pref, setPref] = useState(readPref);
  const set = (p) => setPref((x) => { const n = { ...x, ...p }; savePref(n); return n; });
  const [full, setFull] = useState(false);
  const [fallback, setFallback] = useState(false);
  const [college, setCollege] = useState(null); // the College database (CM2) for the Start here playground
  const root = useRef(null);
  const row = useRef(null);
  const isStart = item.kind === 'start';
  const lesson = isStart ? null : lr?.data?.lesson;
  const extras = isStart ? null : lr?.data?.extras;
  useEffect(() => {
    const f = () => setFull(!!root.current && document.fullscreenElement === root.current);
    document.addEventListener('fullscreenchange', f);
    return () => document.removeEventListener('fullscreenchange', f);
  }, []);
  useEffect(() => { let on = true; if (isStart) loadDatabase('college').then((d) => on && setCollege(d?.sql || null)); return () => { on = false; }; }, [isStart]);
  useEffect(() => {
    if (!fallback) return undefined;
    const esc = (e) => { if (e.key === 'Escape') setFallback(false); };
    document.addEventListener('keydown', esc);
    return () => document.removeEventListener('keydown', esc);
  }, [fallback]);
  const fullscreen = () => {
    if (document.fullscreenElement) { document.exitFullscreen?.(); return; }
    if (fallback) { setFallback(false); return; }
    const p = root.current?.requestFullscreen?.();
    if (p?.catch) p.catch(() => setFallback(true)); else if (!p) setFallback(true);
  };
  if (!isStart && lr?.data === undefined) return <div className="cm-wait" aria-busy="true" />;
  if (!isStart && !lesson) return <div className="cm-card cm-reading" role="status" data-testid="cm-soon">This lesson is coming soon.</div>;
  const layout = pref.layout === 'video' ? 'video' : 'split';
  const split = fitSplit(pref.split);
  const caption = CAPTIONS.some(([k]) => k === pref.cc) ? pref.cc : 'en';
  const cc = pref.captions !== false;
  const speed = SPEEDS.includes(pref.speed) ? pref.speed : 1;
  const points = isStart ? START_VIDEO.points : [lesson.goal, ...(lesson.keyPoints || [])].filter(Boolean);
  const setup = isStart ? college || START_VIDEO.setup : setupSql(lesson);
  const starter = isStart ? START_VIDEO.starter : startSql(lesson);
  const notes = async () => {
    if (!extras?.cheatSheet) return;
    const { downloadCheatSheet } = await import('../../../../lib/lessons/extras/cheatPdf');
    await downloadCheatSheet({ title: lesson.title, course: 'SQL, step by step', sheet: extras.cheatSheet,
      words: { cheat: t('ls.cheatH'), key: t('ls.cheatKey'), syntax: t('ls.cheatSyntax'), mistakes: t('ls.cheatMistakes'), fix: t('ls.cheatFix') } }, lesson.id).catch(() => {});
  };
  const isFull = full || fallback;
  const nextSpeed = () => set({ speed: SPEEDS[(SPEEDS.indexOf(speed) + 1) % SPEEDS.length] });
  const tables = isStart ? 'students' : (lesson.tables || []).map((x) => x.name || x).filter((x) => typeof x === 'string').join(', ');
  // on a phone the playground comes straight under the video card and In this video follows it
  const inThis = (
    <section className="cm-inthis" aria-labelledby="cm-inthis-h" data-testid="cm-inthis">
      <h3 id="cm-inthis-h">In this video</h3>
      <table className="cm-tbl"><tbody>{points.map((p) => <tr key={p}><td>{p}</td></tr>)}</tbody></table>
    </section>
  );
  return (
    <div className={`cm-vscreen ${fallback ? 'cm-full' : ''}`} ref={root} data-layout={layout} data-full={isFull || undefined} data-testid="cm-video-screen">
      <div className="cm-vrow" ref={row} style={layout === 'split' && !phone ? { '--cm-vsplit': `${split}%` } : undefined}>
        <div className="cm-panel cm-vleft">
          <div className="cm-layouts" role="group" aria-label="Layout">
            <span className="cm-mut cm-lay-label">Layout</span>
            <button type="button" className="cm-ibtn" aria-pressed={layout === 'split' && !isFull} onClick={() => { if (isFull) fullscreen(); set({ layout: 'split' }); }} data-testid="cm-lay-split">Video + playground</button>
            <button type="button" className="cm-ibtn" aria-pressed={layout === 'video' && !isFull} onClick={() => { if (isFull) fullscreen(); set({ layout: 'video' }); }} data-testid="cm-lay-video">Video only</button>
            <button type="button" className="cm-ibtn" aria-pressed={isFull} onClick={fullscreen} data-testid="cm-lay-full">{isFull ? 'Exit full screen' : 'Full screen'}</button>
          </div>
          <div className="cm-vhead"><h2 className="cm-h2">{item.title}</h2><span className="cm-mut">{timeText(item.minutes)}</span></div>
          <Player src={!isStart && hasVideo(lesson) ? lesson.video.src : ''} title={item.title} minutes={item.minutes} onFull={fullscreen} full={isFull}
            cc={cc} onCc={() => set({ captions: !cc })} speed={speed} onSpeed={nextSpeed} />
          <div className="cm-vbar">
            <div className="cm-chips" role="group" aria-label="Captions">
              {CAPTIONS.map(([k, l]) => <button key={k} type="button" className="cm-chip" aria-pressed={caption === k} onClick={() => set({ cc: k })} data-testid={`cm-cc-${k}`}>{l}</button>)}
              <button type="button" className="cm-chip" aria-pressed={cc} onClick={() => set({ captions: !cc })} data-testid="cm-cc-chip">{cc ? 'Captions on' : 'Captions off'}</button>
              <button type="button" className="cm-chip" onClick={nextSpeed} aria-label={`Speed ${speed}x`} data-testid="cm-speed-chip">{speed}x</button>
            </div>
            <span className="cm-vlinks">
              <button type="button" className="cm-textbtn" disabled title="Coming soon" data-testid="cm-slides">Slides</button>
              <span aria-hidden="true">&middot;</span>
              <button type="button" className="cm-textbtn" onClick={notes} disabled={!extras?.cheatSheet} title={extras?.cheatSheet ? 'Download the notes as a PDF' : 'Coming soon'} data-testid="cm-notes-pdf">Download notes</button>
            </span>
          </div>
          {!phone && inThis}
        </div>
        {layout === 'split' && !phone && (
          <Divider value={split} min={VIDEO_SPLIT.min} max={VIDEO_SPLIT.max} def={VIDEO_SPLIT.def} step={VIDEO_SPLIT.step} set={(n) => set({ split: n })} boxRef={row} label="Resize the video" testid="cm-vdivider" />
        )}
        {layout === 'split' && (
          <ModePlayground setup={setup} starter={starter} docKey={item.key} lessonId={isStart ? null : lesson.id} note={lr?.state?.note} onNote={(n) => lr?.setNote?.(n)} t={t}
            tables={tables} empty={isStart ? 'Press Run to see your first result.' : 'Try it while you watch.'} />
        )}
        {phone && <div className="cm-panel cm-vafter">{inThis}</div>}
      </div>
    </div>
  );
}
