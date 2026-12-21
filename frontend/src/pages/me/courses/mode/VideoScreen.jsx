// SQL course mode (PR CM1), screen a) Video: the video on the left with its controls (play, time, progress, speed and
// full screen), Download cheat sheet and "In this video". On the right, the SQL playground (ModePlayground), with a
// draggable bar between them (Left / Right move it, double-click resets; between VIDEO_SPLIT.min and .max per cent).
// Layout buttons: Video + playground, Video only, Full screen. The course sidebar keeps the one shown or hidden choice
// the student made (CourseMode.jsx); the button above the item hides it here as anywhere.
// On a phone the video and the playground stack. A lesson's video is the one an admin uploaded (Admin -> Courses -> SQL
// -> Lesson videos, laid over the lesson as lesson.video.src with its length by progress.js loadLessonData); the Start
// here video is the one uploaded for start-video.
// Plan SQL-COURSE-FIX:
//   A2  how much of the video was really watched is counted here (seconds of normal play: the time moving forward a
//       little at a time while it plays; a seek or a jump never counts), saved to the account about every 15 s and on
//       pause and end (POST /api/me/lessons/<id>/steps/watch, app/lessons/steps.py), and read back on a reload. Mark as
//       complete waits for 90 per cent; the video ending after that much watching marks it complete by itself.
//   B3  Full screen (the layout button and the player's own button) puts the PLAYER in full screen: the video fills
//       the screen (object-fit: contain). Esc and the button leave it; the buttons follow fullscreenchange. iPhone
//       Safari: the video's own full screen (webkitEnterFullscreen). A browser with neither: the player fills the
//       window. On a phone the screen turns to landscape where the browser allows it.
//   B4  the player is sized by the height there is, keeping 16:9, so its controls are always on screen.
//   B5  the real length (the uploaded file's, else the file's own once read), never a guessed one.
//   B6  a title card (the lesson number and title) until the video first plays.
//   B7  Start here without an uploaded video shows no player; a lesson without one keeps "Video coming soon".
// PR SCF-2:
//   the title card's title is sized to its player (fit by width and height, at most 3 lines, never cut), measured
//   again whenever the player changes size; Video + playground puts the playground under the video when this screen
//   is narrower than STACK_BELOW px (lib/courseFit.js), so the video is never squeezed beside it.
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';
import { IcMaximize, IcMinimize, IcPause, IcPlay } from '../../../../components/icons';
import { hasVideo } from '../../../../lib/lessons/player';
import { setupSql } from '../../../../lib/lessons/engine';
import { videoOf } from '../../../../lib/lessons/videos';
import { saveStep } from '../../../../lib/lessons/stepStore';
import { useStepT } from '../../../../lib/lessons/stepStrings';
import Divider, { clampTo } from '../../practice/problem/Divider';
import { startSql } from '../pg/SqlPlayground';
import ModePlayground from './ModePlayground';
import { loadDatabase } from './sources';
import { clockText } from './items';
import { fitFont, isVideoStacked, titleFits } from '../../../../lib/courseFit';

export const VIDEO_SPLIT = { min: 35, max: 80, def: 60, step: 2 };
const fitSplit = clampTo(VIDEO_SPLIT.min, VIDEO_SPLIT.max, VIDEO_SPLIT.def);
const PREF = 'nm7-sqlcourse-video'; // { split, layout, speed } in this browser
const readPref = () => { try { return JSON.parse(localStorage.getItem(PREF) || '{}') || {}; } catch { return {}; } };
const savePref = (v) => { try { localStorage.setItem(PREF, JSON.stringify(v)); } catch { /* not remembered */ } };
const SPEEDS = [0.75, 1, 1.25, 1.5, 2];
/** A2: watched at least this much (per cent) before Mark as complete; saved this often while playing (ms). */
export const WATCH_DONE = 90;
export const SAVE_EVERY = 15000;
/** A2: the most one timeupdate step may move (seconds, times the speed) and still count as normal play. */
const STEP_MAX = 1.5;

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

/** A2, pure: the watched seconds after one timeupdate. `last` is the time at the step before (null right after a
 *  play, a seek or a jump); only a small step forward while playing counts. */
export function watchStep(watched, last, now, { playing = true, seeking = false, rate = 1 } = {}) {
  if (!playing || seeking || last == null || !Number.isFinite(now)) return watched;
  const d = now - last;
  return d > 0 && d <= STEP_MAX * Math.max(1, rate) + 0.25 ? watched + d : watched;
}
/** Whole per cent watched (0 without a length). */
export const watchPct = (watched, len) => (len > 0 ? Math.min(100, Math.floor((watched * 100) / len)) : 0);

/** A2: counts the seconds really watched on `videoRef`, keeps them on the account (`save(body)`, throttled), and
 *  reports { watchedS, pct } on every whole per cent. `start`: the seconds saved before (a reload continues). */
function useWatch({ videoRef, active, len, start, save, onEnded }) {
  const watched = useRef(0);
  const last = useRef(null);
  const saved = useRef(0);
  const lenRef = useRef(len);
  lenRef.current = len;
  const saveRef = useRef(save);
  saveRef.current = save;
  const endRef = useRef(onEnded);
  endRef.current = onEnded;
  const [pct, setPct] = useState(0);
  useEffect(() => {
    if (start > watched.current) { watched.current = start; saved.current = Math.max(saved.current, start); setPct(watchPct(start, lenRef.current)); }
  }, [start]);
  useEffect(() => { setPct(watchPct(watched.current, len)); }, [len]);
  const flush = useCallback((complete = false, quiet = false) => { // stable: it reads the latest save
    if (!saveRef.current || !lenRef.current) return null;
    if (!complete && watched.current - saved.current < 1) return null;
    saved.current = watched.current;
    return saveRef.current({ watchedS: Math.round(watched.current * 10) / 10, durationS: Math.round(lenRef.current * 10) / 10, complete }, quiet);
  }, []);
  useEffect(() => {
    const el = videoRef.current;
    if (!el) return undefined;
    const tick = () => {
      const was = watched.current;
      watched.current = watchStep(was, last.current, el.currentTime, { playing: !el.paused, seeking: el.seeking, rate: el.playbackRate || 1 });
      last.current = el.seeking ? null : el.currentTime;
      if (Math.floor(was) !== Math.floor(watched.current)) setPct(watchPct(watched.current, lenRef.current));
    };
    const restart = () => { last.current = null; };
    const play = () => { last.current = el.currentTime; };
    const pause = () => { last.current = null; flush(); };
    const ended = () => { tick(); last.current = null; setPct(watchPct(watched.current, lenRef.current)); endRef.current?.(watchPct(watched.current, lenRef.current)); };
    const on = [['timeupdate', tick], ['seeking', restart], ['seeked', restart], ['play', play], ['pause', pause], ['ended', ended]];
    on.forEach(([k, f]) => el.addEventListener(k, f));
    const timer = setInterval(() => { if (!el.paused) flush(); }, SAVE_EVERY);
    const hide = () => flush(false, true);
    window.addEventListener('pagehide', hide);
    return () => { on.forEach(([k, f]) => el.removeEventListener(k, f)); clearInterval(timer); window.removeEventListener('pagehide', hide); flush(false, true); };
  }, [videoRef, active, flush]);
  return { pct, watched, flush };
}

/** B3: the player's own full screen, with the fallbacks; returns [full, toggle]. */
function useFullScreen(boxRef, videoRef, phone) {
  const [native, setNative] = useState(false);
  const [fallback, setFallback] = useState(false);
  const lock = () => { if (!phone) return; try { const p = window.screen?.orientation?.lock?.('landscape'); p?.catch?.(() => {}); } catch { /* not allowed here */ } };
  const unlock = () => { try { window.screen?.orientation?.unlock?.(); } catch { /* not locked */ } };
  useEffect(() => {
    const change = () => {
      const el = document.fullscreenElement || document.webkitFullscreenElement || null;
      const on = !!el && el === boxRef.current;
      setNative(on);
      if (on) lock(); else unlock();
    };
    document.addEventListener('fullscreenchange', change);
    document.addEventListener('webkitfullscreenchange', change);
    const v = videoRef.current;
    const iosEnd = () => setNative(false);
    v?.addEventListener('webkitendfullscreen', iosEnd);
    return () => { document.removeEventListener('fullscreenchange', change); document.removeEventListener('webkitfullscreenchange', change); v?.removeEventListener('webkitendfullscreen', iosEnd); };
  });
  useEffect(() => {
    if (!fallback) return undefined;
    const esc = (e) => { if (e.key === 'Escape') { setFallback(false); unlock(); } };
    document.addEventListener('keydown', esc);
    return () => document.removeEventListener('keydown', esc);
  }, [fallback]);
  const own = () => {
    const v = videoRef.current;
    if (v?.webkitEnterFullscreen && !document.fullscreenEnabled) { try { v.webkitEnterFullscreen(); setNative(true); return; } catch { /* the page's own below */ } }
    setFallback(true); lock();
  };
  const toggle = () => {
    if (document.fullscreenElement || document.webkitFullscreenElement) { (document.exitFullscreen || document.webkitExitFullscreen)?.call(document)?.catch?.(() => {}); return; }
    if (fallback) { setFallback(false); unlock(); return; }
    const box = boxRef.current;
    const req = box?.requestFullscreen || box?.webkitRequestFullscreen;
    if (!req) { own(); return; }
    try { const p = req.call(box); if (p?.catch) p.catch(own); } catch { own(); }
  };
  return [native || fallback, toggle, fallback];
}

/** B4: the widest the player may be so all of it (its controls too) fits in the height there is, at 16:9. */
function useFit(leftRef, boxRef, phone, stacked, deps) {
  const [maxW, setMaxW] = useState(null);
  useEffect(() => {
    const fit = () => {
      const left = leftRef.current;
      const box = boxRef.current;
      if (!left || !box) return;
      let h;
      const screen = stacked ? left.closest('.cm-screen') : null;
      if (screen) { // SCF-2, stacked on a computer: the screen scrolls; the height it shows under what sits above the player
        const above = box.getBoundingClientRect().top - screen.getBoundingClientRect().top + screen.scrollTop;
        h = screen.clientHeight - above - 8;
      } else if (phone) { // the page scrolls: the window less the bars that stay on screen
        const bar = (sel) => document.querySelector(sel)?.getBoundingClientRect().height || 0;
        const top = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--app-top')) || 60;
        h = window.innerHeight - top - bar('.cm-crumb') - bar('.cm-bottom') - 24;
      } else { // the left panel scrolls: its height under what sits above the player
        const pad = parseFloat(getComputedStyle(left).paddingBottom) || 0;
        const above = box.getBoundingClientRect().top - left.getBoundingClientRect().top + left.scrollTop;
        h = left.clientHeight - above - pad;
      }
      if (!(h > 0)) return;
      setMaxW(Math.max(240, Math.floor((h * 16) / 9)));
    };
    fit();
    const ro = typeof ResizeObserver === 'function' ? new ResizeObserver(fit) : null;
    if (ro && leftRef.current) ro.observe(leftRef.current);
    const screen = leftRef.current?.closest?.('.cm-screen');
    if (ro && screen) ro.observe(screen);
    window.addEventListener('resize', fit);
    return () => { ro?.disconnect(); window.removeEventListener('resize', fit); };
  }, [phone, stacked, ...deps]); // eslint-disable-line react-hooks/exhaustive-deps
  return maxW;
}

/** SCF-2: the width of `ref`'s element (0 until measured), followed as it changes. */
function useWidth(ref, on) {
  const [w, setW] = useState(0);
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return undefined;
    const read = () => setW(Math.round(el.getBoundingClientRect().width));
    read();
    const ro = typeof ResizeObserver === 'function' ? new ResizeObserver(read) : null;
    ro?.observe(el);
    window.addEventListener('resize', read);
    return () => { ro?.disconnect(); window.removeEventListener('resize', read); };
  }, [ref, on]);
  return w;
}

/** SCF-2: the poster title's font size fitted to the poster (the largest that fits by width and height on at most
 *  3 lines, everything on the poster inside it); a very small player also gets the tight poster (data-tight: smaller
 *  play button and padding, no brand line). Measured again when the poster changes size. */
export function fitPoster(box, el) {
  if (!box || !el || !box.clientWidth || !box.clientHeight) return null;
  const fits = (px) => {
    el.style.fontSize = `${px}px`;
    const lineH = parseFloat(getComputedStyle(el).lineHeight) || px * 1.25;
    return titleFits({ titleW: el.clientWidth, titleScrollW: el.scrollWidth, titleH: el.getBoundingClientRect().height, lineH, boxH: box.clientHeight, boxScrollH: box.scrollHeight });
  };
  const max = Math.max(14, Math.min(40, Math.round(box.clientWidth / 12))); // in proportion to the player
  delete box.dataset.tight;
  let size = fitFont(fits, { min: 13, max });
  if (!fits(size)) { box.dataset.tight = 'true'; size = fitFont(fits, { min: 9, max }); }
  el.style.fontSize = `${size}px`;
  return size;
}
function usePosterFit(boxRef, titleRef, text) {
  useLayoutEffect(() => {
    const box = boxRef.current;
    const run = () => fitPoster(box, titleRef.current);
    run();
    const ro = typeof ResizeObserver === 'function' && box ? new ResizeObserver(run) : null;
    ro?.observe(box);
    return () => ro?.disconnect();
  }, [boxRef, titleRef, text]);
}

/** B6: the title card over the player until the video first plays (and the card of a lesson with no video yet). */
function TitleCard({ kicker, title, onPlay, soon, brand = 'SQL, step by step' }) {
  const box = useRef(null);
  const head = useRef(null);
  usePosterFit(box, head, `${kicker}|${title}|${soon}`);
  return (
    <div className="cm-poster" ref={box} data-testid={soon ? 'cm-video-soon' : 'cm-poster'} onClick={onPlay} role={onPlay ? 'presentation' : undefined}>
      <span className="cm-poster-brand" aria-hidden="true">nm7 · {brand}</span>
      <span className="cm-poster-kicker">{kicker}</span>
      <strong className="cm-poster-title" ref={head} data-testid="cm-poster-title">{title}</strong>
      {soon
        ? <span className="cm-poster-soon">Video coming soon. Read the points below and try the query in the playground.</span>
        : (
          <button type="button" className="cm-bigplay" onClick={(e) => { e.stopPropagation(); onPlay(); }} aria-label={`Play ${title}`} data-testid="cm-poster-play">
            <svg width="22" height="22" viewBox="0 0 24 24" fill="#5b4bdb" aria-hidden="true"><path d="M8 5v14l11-7z" /></svg>
          </button>
        )}
    </div>
  );
}

/** The player: the video (or the "Video coming soon" card), the title card until it first plays, and play, time,
 *  progress, speed and full screen. */
function Player({ src, title, kicker, len, setLen, videoRef, boxRef, full, onFull, fallback, speed, onSpeed, maxW, brand }) {
  const [playing, setPlaying] = useState(false);
  const [started, setStarted] = useState(false);
  const [at, setAt] = useState(0);
  useEffect(() => { if (videoRef.current) videoRef.current.playbackRate = speed; }, [speed, videoRef]);
  const has = !!src;
  const play = () => { const el = videoRef.current; if (el) el.play?.()?.catch?.(() => {}); };
  const toggle = () => { const el = videoRef.current; if (!el) return; if (el.paused) play(); else el.pause?.(); };
  const pct = len ? Math.min(100, (at / len) * 100) : 0;
  return (
    <div className="cm-player" ref={boxRef} data-pfull={fallback || undefined} data-full={full || undefined} style={maxW && !full ? { maxWidth: maxW } : undefined} data-testid="cm-player">
      <div className="cm-video" data-state={has ? 'video' : 'soon'}>
        {has && (
          <video ref={videoRef} src={src} title={title} preload="metadata" playsInline onClick={toggle}
            onPlay={() => { setPlaying(true); setStarted(true); }} onPause={() => setPlaying(false)}
            onTimeUpdate={(e) => setAt(e.currentTarget.currentTime)}
            onLoadedMetadata={(e) => { const d = e.currentTarget.duration; if (Number.isFinite(d) && d > 0) setLen(d); e.currentTarget.playbackRate = speed; }}
            data-testid="cm-video-el" />
        )}
        {(!has || !started) && <TitleCard kicker={kicker} title={title} soon={!has} onPlay={has ? play : null} brand={brand} />}
        {has && (
          <div className="cm-controls" role="toolbar" aria-label="Video controls">
            <button type="button" className="cm-vb" onClick={toggle} aria-label={playing ? 'Pause' : 'Play'} data-testid="cm-play">{playing ? <IcPause size={13} /> : <IcPlay size={13} />}</button>
            <span className="cm-time" data-testid="cm-time">{len ? `${clockText(at)} / ${clockText(len)}` : ''}</span>
            <span className="cm-vprog"><i style={{ width: `${pct}%` }} />
              <input className="cm-seek" type="range" min={0} max={Math.max(1, Math.round(len || 0))} value={Math.round(at)} disabled={!len} aria-label="Video progress"
                onChange={(e) => { if (videoRef.current) videoRef.current.currentTime = Number(e.target.value); setAt(Number(e.target.value)); }} data-testid="cm-seek" />
            </span>
            <button type="button" className="cm-vb" onClick={onSpeed} title="Speed" aria-label={`Speed ${speed}x`} data-testid="cm-speed">{speed}x</button>
            <button type="button" className="cm-vb" onClick={onFull} aria-label={full ? 'Exit full screen' : 'Full screen'} aria-pressed={full} data-testid="cm-video-full">{full ? <IcMinimize size={13} /> : <IcMaximize size={13} />}</button>
          </div>
        )}
      </div>
    </div>
  );
}

/** PLAN DSA-BEGINNER: another course (DSA) passes its own right panel (`side`, in place of the SQL playground, with its
 *  label for the layout button), its points ("In this video") and its name (`brand`); left out, the SQL course's.
 *  videoOnly: no right panel and no layout choice (the video alone); below: shown under the video (a Start here
 *  unit's text, as DSA How to learn). */
export default function VideoScreen({ item, lr, phone, vids, onMark, side = null, sideLabel = 'playground', points: givenPoints = null, brand = 'SQL, step by step', videoOnly = false, below = null }) {
  const t = useStepT();
  const [pref, setPref] = useState(readPref);
  const set = (p) => setPref((x) => { const n = { ...x, ...p }; savePref(n); return n; });
  const [college, setCollege] = useState(null); // the College database (CM2) for the Start here playground
  const row = useRef(null);
  const screenRef = useRef(null);
  const left = useRef(null);
  const box = useRef(null);
  const video = useRef(null);
  const isStart = item.kind === 'start';
  const lesson = isStart ? null : lr?.data?.lesson;
  const extras = isStart ? null : lr?.data?.extras;
  const startVid = isStart ? videoOf(vids, item.startId) : null;
  const src = isStart ? startVid?.url || '' : hasVideo(lesson) ? lesson.video.src : '';
  const known = (isStart ? startVid?.durationS : lesson?.video?.durationS) || item.durationS || null;
  const [metaLen, setMetaLen] = useState(null);
  const len = known || metaLen;
  const lessonId = isStart ? null : lesson?.id || null;
  const record = lr?.record;
  // saved for the account; on leaving (quiet) straight to the store, so the next item's state is never touched
  const save = useCallback((body, quiet) => {
    if (!lessonId) return null;
    if (quiet || !record) return saveStep(lessonId, 'watch', body).catch(() => null);
    return record('watch', body);
  }, [lessonId, record]);
  const [ended, setEnded] = useState(false);
  const onEnded = useCallback((p) => { if (p >= WATCH_DONE) setEnded(true); }, []);
  const has = !!src;
  const ready = isStart || lr?.data !== undefined;
  const w = useWatch({ videoRef: video, active: ready && has, len, start: Number(lr?.state?.watch?.watchedS) || 0, save, onEnded });
  const [full, toggleFull, fallback] = useFullScreen(box, video, phone);
  const layout = videoOnly || pref.layout === 'video' ? 'video' : 'split';
  // SCF-2: Video + playground on a screen narrower than STACK_BELOW px: the playground under the video, as on a phone
  const screenW = useWidth(screenRef, ready);
  const stacked = layout === 'split' && !phone && isVideoStacked(screenW);
  const under = phone || stacked;
  const maxW = useFit(left, box, phone, stacked, [layout, !!src, lr?.data]);
  // A2: tell the bottom bar how much was watched (Mark as complete waits for 90 per cent) and how to complete it
  const setWatchLive = lr?.setWatchLive;
  const { flush } = w;
  useEffect(() => {
    if (!ready) return;
    setWatchLive?.({ key: item.key, has, pct: has ? w.pct : 100, complete: () => flush(true) });
  }, [ready, has, w.pct, item.key, setWatchLive, flush]);
  useEffect(() => () => setWatchLive?.(null), [setWatchLive]);
  // A2: the video ended after 90 per cent of real watching: complete, as Mark as complete does
  const live = lr?.watchLive?.key === item.key ? lr.watchLive : null;
  const livePct = live ? live.pct : 0;
  useEffect(() => { if (ended && onMark && livePct >= WATCH_DONE) { setEnded(false); onMark(); } }, [ended, onMark, livePct]);
  useEffect(() => { let on = true; if (isStart && !side && !videoOnly) loadDatabase('college').then((d) => on && setCollege(d?.sql || null)); return () => { on = false; }; }, [isStart, side, videoOnly]);
  if (!ready) return <div className="cm-wait" aria-busy="true" />;
  if (!isStart && !lesson) return <div className="cm-card cm-reading" role="status" data-testid="cm-soon">This lesson is coming soon.</div>;
  const split = fitSplit(pref.split);
  const speed = SPEEDS.includes(pref.speed) ? pref.speed : 1;
  const points = givenPoints || (isStart ? START_VIDEO.points : [lesson.goal, ...(lesson.keyPoints || [])].filter(Boolean));
  const setup = side ? '' : isStart ? college || START_VIDEO.setup : setupSql(lesson);
  const starter = side ? '' : isStart ? START_VIDEO.starter : startSql(lesson);
  // C8: the lesson's cheat sheet as a PDF (lib/lessons/extras/cheatPdf), only where the lesson has one
  const sheet = async () => {
    if (!extras?.cheatSheet) return;
    const { downloadCheatSheet } = await import('../../../../lib/lessons/extras/cheatPdf');
    await downloadCheatSheet({ title: lesson.title, course: brand, sheet: extras.cheatSheet,
      words: { cheat: t('ls.cheatH'), key: t('ls.cheatKey'), syntax: t('ls.cheatSyntax'), mistakes: t('ls.cheatMistakes'), fix: t('ls.cheatFix') } }, lesson.id).catch(() => {});
  };
  const nextSpeed = () => set({ speed: SPEEDS[(SPEEDS.indexOf(speed) + 1) % SPEEDS.length] });
  const tables = side ? '' : isStart ? 'students' : (lesson.tables || []).map((x) => x.name || x).filter((x) => typeof x === 'string').join(', ');
  const showPlayer = has || !isStart; // B7: Start here shows no player until its video is uploaded
  const kicker = isStart ? 'Start here' : `Lesson ${item.display || ''}`.trim();
  const title = isStart ? item.title : item.lessonTitle || lesson.title || item.title;
  // on a phone (and stacked, SCF-2) the playground comes straight under the video card and In this video follows it
  const inThis = (
    <section className="cm-inthis" aria-labelledby="cm-inthis-h" data-testid="cm-inthis">
      <h3 id="cm-inthis-h">In this video</h3>
      <table className="cm-tbl"><tbody>{points.map((p) => <tr key={p}><td>{p}</td></tr>)}</tbody></table>
    </section>
  );
  return (
    <div className="cm-vscreen" ref={screenRef} data-layout={layout} data-full={full || undefined} data-stack={stacked || undefined} data-testid="cm-video-screen">
      <div className="cm-vrow" ref={row} style={layout === 'split' && !under ? { '--cm-vsplit': `${split}%` } : undefined}>
        <div className="cm-panel cm-vleft" ref={left}>
          {!videoOnly && <div className="cm-layouts" role="group" aria-label="Layout">
            <span className="cm-mut cm-lay-label">Layout</span>
            <button type="button" className="cm-ibtn" aria-pressed={layout === 'split' && !full} onClick={() => { if (full) toggleFull(); set({ layout: 'split' }); }} data-testid="cm-lay-split">Video + {sideLabel}</button>
            <button type="button" className="cm-ibtn" aria-pressed={layout === 'video' && !full} onClick={() => { if (full) toggleFull(); set({ layout: 'video' }); }} data-testid="cm-lay-video">Video only</button>
            {has && <button type="button" className="cm-ibtn" aria-pressed={full} onClick={toggleFull} data-testid="cm-lay-full">{full ? 'Exit full screen' : 'Full screen'}</button>}
          </div>}
          <div className="cm-vhead">
            <h2 className="cm-h2">{item.title}</h2>
            {has && len ? <span className="cm-mut" data-testid="cm-vlen">{clockText(len)}{onMark && w.pct < WATCH_DONE ? ` · ${w.pct}% watched` : ''}</span> : null}
          </div>
          {showPlayer && (
            <Player src={src} title={title} kicker={kicker} len={len} setLen={setMetaLen} videoRef={video} boxRef={box} full={full} fallback={fallback}
              onFull={toggleFull} speed={speed} onSpeed={nextSpeed} maxW={maxW} brand={brand} />
          )}
          {extras?.cheatSheet && (
            <div className="cm-vbar">
              <button type="button" className="cm-textbtn" onClick={sheet} title="Download the cheat sheet as a PDF" data-testid="cm-sheet-pdf">Download cheat sheet</button>
            </div>
          )}
          {!under && inThis}
          {below && <div className="cm-vbelow" data-testid="cm-vbelow">{below}</div>}
        </div>
        {layout === 'split' && !under && (
          <Divider value={split} min={VIDEO_SPLIT.min} max={VIDEO_SPLIT.max} def={VIDEO_SPLIT.def} step={VIDEO_SPLIT.step} set={(n) => set({ split: n })} boxRef={row} label="Resize the video" testid="cm-vdivider" />
        )}
        {layout === 'split' && side}
        {layout === 'split' && !side && (
          <ModePlayground setup={setup} starter={starter} docKey={item.key} lessonId={lessonId} t={t} tables={tables} empty={isStart ? 'Press Run to see your first result.' : ''} />
        )}
        {under && <div className="cm-panel cm-vafter">{inThis}</div>}
      </div>
    </div>
  );
}
