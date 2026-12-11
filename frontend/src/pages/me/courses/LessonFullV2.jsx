// nm7 Courses, the lesson's full screen layout (PR FS, a pilot on SQL Chapter 3; every lesson of every course since
// PR FS-ALL). LessonPage.jsx shows it while a lesson is in full screen, or in focus mode when the browser refused full
// screen; this file is its own chunk, fetched once a lesson is on screen.
// - Top: a thin bar with the course > lesson breadcrumb, the 1 Step through | 2 Try it | 3 Practise switch (a locked
//   part shows disabled with its reason in its title), Step x of y, Focus mode and Exit full screen.
// - Middle (Step through): the step's words on the left and the scene on the right, with a divider between them
//   (drag, Left / Right arrows while focused, double-click puts it back at 32%; 18 to 60% of the width). The scene is
//   scaled to fit the space left (a transform worked out from its own size), so the page never scrolls: refit on every
//   step, size change (ResizeObserver), divider move and full screen change. Phones: words above, scene under, no divider.
// - Bottom: one pill of icon buttons: Back, Play all / Pause, Replay step, Next, then Smaller, Fit, Bigger for the
//   scene (zoom 50 to 250% on top of the fit, Ctrl + mouse wheel too; drag the scene to move it when zoomed in; Fit
//   puts both back). Step dots on the left. The last step's Next is "Next: Try it"; Try it and Practise show
//   Back / Next between the parts, and Practise leads to the next lesson (across chapters), still in full screen; the
//   course's last lesson offers Back to course instead (leaving the lesson page leaves full screen).
// - Scenes measured in screen pixels (join lines, flying rows and pills, the DSA code panel's drag handle) divide by
//   the scale (sceneScale.js). Dragging the zoomed scene never starts on a control inside it (a tab, a drag handle).
// - The divider and the zoom are remembered per student in this browser (the key carries the account id; every read
//   and write is wrapped, so a private window just doesn't remember).
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { IcArrowLeft, IcArrowRight, IcCheck, IcCheckCircle, IcChevronRight, IcFocus, IcLock, IcMaximize, IcMinimize, IcMinus, IcPause, IcPlay, IcPlus, IcRefresh, IcX } from '../../../components/icons';
import { LABELS } from '../../../lib/lessons/engine';
import { canBack, canNext, chips } from '../../../lib/lessons/player';
import { coursePath, lessonPath } from '../../../lib/lessons';

export const SPLIT_DEFAULT = 32;
export const SPLIT_MIN = 18;
export const SPLIT_MAX = 60;
export const ZOOM_MIN = 0.5;
export const ZOOM_MAX = 2.5;
export const ZOOM_STEP = 0.25; // the Smaller / Bigger buttons
export const WHEEL_STEP = 0.1; // Ctrl + mouse wheel
export const FIT_MAX = 1.5; // the scene grows up to 1.5 times its size on a big screen
export const FIT_MIN = 0.2;
const MUTATION_MS = 120; // the scene changed inside: measured again this long after the last change

const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
const round2 = (v) => Math.round(v * 100) / 100;
export const clampSplit = (v) => (Number.isFinite(v) ? clamp(Math.round(v), SPLIT_MIN, SPLIT_MAX) : SPLIT_DEFAULT);
export const clampZoom = (v) => (Number.isFinite(v) ? clamp(round2(v), ZOOM_MIN, ZOOM_MAX) : 1);

/** The scale that fits a scene of natW x natH inside a box of boxW x boxH (FIT_MIN to FIT_MAX; 1 when a size is unknown). */
export function fitScale(natW, natH, boxW, boxH, { min = FIT_MIN, max = FIT_MAX } = {}) {
  if (!(natW > 0 && natH > 0 && boxW > 0 && boxH > 0)) return 1;
  return clamp(Math.min(boxW / natW, boxH / natH), min, max);
}

/** Tries the scene laid out at a few widths around the box's (`layoutAt(width)` lays it out and returns its natural
 *  { w, h, cut }): tables wrap under each other in a narrow layout and sit side by side in a wide one. The layout that
 *  can be shown biggest wins: { s, layout, w, h }. A layout that cuts something off (`cut` > 0: a part narrower than
 *  its contents) only counts when every layout cuts; then the one that cuts least wins (w grows by the cut). */
export const LAYOUT_WIDTHS = [0.6, 0.8, 1, 1.3, 1.7, 2.2, 3];
export function bestFit(boxW, boxH, layoutAt, opts) {
  let best = null;
  let leastCut = null;
  for (const k of LAYOUT_WIDTHS) {
    const layout = Math.round(boxW * k);
    const { w, h, cut = 0 } = layoutAt(layout);
    if (!(w > 0 && h > 0)) continue;
    if (cut > 0) {
      if (!leastCut || cut < leastCut.cut) leastCut = { s: fitScale(w + cut, h, boxW, boxH, opts), layout, w: w + cut, h, cut };
      continue;
    }
    const s = fitScale(w, h, boxW, boxH, opts);
    if (!best || s > best.s + 0.001) best = { s, layout, w, h };
  }
  if (!best && leastCut) best = { s: leastCut.s, layout: leastCut.layout, w: leastCut.w, h: leastCut.h };
  return best || { s: 1, layout: boxW, w: 0, h: 0 };
}

/** How far the scene may be moved when zoomed in: half of what sticks out on each side (0 when it fits). */
export const panLimit = (size, scale, box) => Math.max(0, (size * scale - box) / 2);
export function clampPan(pan, fit, zoom) {
  if (zoom <= 1) return { x: 0, y: 0 };
  const S = fit.s * zoom;
  const lx = panLimit(fit.w, S, fit.bw);
  const ly = panLimit(fit.h, S, fit.bh);
  return { x: clamp(pan.x, -lx, lx), y: clamp(pan.y, -ly, ly) };
}

/* ---------- remembered per student ---------- */
export const FS2_KEY = 'nm7-lesson-fs2';
export const fs2Key = (uid) => (uid ? `${FS2_KEY}:${uid}` : FS2_KEY);
export function readFs2(uid) {
  try {
    const v = JSON.parse(localStorage.getItem(fs2Key(uid)) || 'null');
    return { split: clampSplit(Number(v?.split ?? SPLIT_DEFAULT)), zoom: clampZoom(Number(v?.zoom ?? 1)) };
  } catch {
    return { split: SPLIT_DEFAULT, zoom: 1 };
  }
}
export function saveFs2(uid, v) {
  try { localStorage.setItem(fs2Key(uid), JSON.stringify({ split: v.split, zoom: v.zoom })); } catch { /* private window: not remembered */ }
}

/** The divider and the zoom (remembered), and the pan (not remembered). */
export function useFs2View(uid) {
  const [saved, setSaved] = useState(() => readFs2(uid));
  const [pan, setPan] = useState({ x: 0, y: 0 });
  const set = useCallback((patch) => setSaved((was) => {
    const next = { ...was, ...patch };
    if (next.split === was.split && next.zoom === was.zoom) return was;
    saveFs2(uid, next);
    return next;
  }), [uid]);
  const setSplit = useCallback((v) => set({ split: clampSplit(v) }), [set]);
  const setZoom = useCallback((v) => setSaved((was) => {
    const zoom = clampZoom(typeof v === 'function' ? v(was.zoom) : v);
    if (zoom === was.zoom) return was;
    const next = { ...was, zoom };
    saveFs2(uid, next);
    return next;
  }), [uid]);
  const fitNow = useCallback(() => { setZoom(1); setPan({ x: 0, y: 0 }); }, [setZoom]);
  return { split: saved.split, zoom: saved.zoom, pan, setSplit, setZoom, setPan, fitNow };
}

/* ---------- the divider ---------- */
export function Divider({ value, onChange, label }) {
  const drag = useRef(false);
  const at = (e) => {
    const box = e.currentTarget.parentElement?.getBoundingClientRect();
    if (!box || !box.width) return;
    onChange(clampSplit(((e.clientX - box.left) / box.width) * 100));
  };
  return (
    <div className="cx-fs2-divider" role="separator" aria-orientation="vertical" aria-label={label} title={label} tabIndex={0}
      aria-valuenow={value} aria-valuemin={SPLIT_MIN} aria-valuemax={SPLIT_MAX} aria-valuetext={`${value}%`} data-testid="cx-fs2-divider"
      onPointerDown={(e) => { drag.current = true; e.currentTarget.setPointerCapture?.(e.pointerId); e.preventDefault(); }}
      onPointerMove={(e) => { if (drag.current) at(e); }}
      onPointerUp={(e) => { drag.current = false; e.currentTarget.releasePointerCapture?.(e.pointerId); }}
      onPointerCancel={() => { drag.current = false; }}
      onDoubleClick={() => onChange(SPLIT_DEFAULT)}
      onKeyDown={(e) => {
        const by = { ArrowLeft: -2, ArrowRight: 2, ArrowDown: -2, ArrowUp: 2 }[e.key];
        if (by) { e.preventDefault(); onChange(clampSplit(value + by)); } else if (e.key === 'Home') { e.preventDefault(); onChange(SPLIT_MIN); } else if (e.key === 'End') { e.preventDefault(); onChange(SPLIT_MAX); }
      }}>
      <span className="cx-fs2-grip" aria-hidden="true" />
    </div>
  );
}

/* ---------- the scene, scaled to fit ---------- */
/** The parts of a scene that clip what is inside them sideways (overflow hidden or clip, e.g. a table's frame; not a
 *  line of text shortened with an ellipsis on purpose). */
export const clippers = (inner) => [inner, ...inner.querySelectorAll('*')].filter((el) => {
  if (!(el.clientWidth > 20)) return false;
  const st = getComputedStyle(el);
  return (st.overflowX === 'hidden' || st.overflowX === 'clip') && st.textOverflow !== 'ellipsis';
});
/** How much wider the scene would need to be for none of them to cut anything off (0 when nothing is cut). */
export function clippedBy(els) {
  let m = 0;
  for (const el of els) m = Math.max(m, el.scrollWidth - el.clientWidth);
  return m > 1 ? m : 0;
}

/** Measures the scene (`inner`) against its box and returns { s, w, h, bw, bh }; refits on `deps`, on any size
 *  change of either (ResizeObserver), on a change inside the scene (MutationObserver, after a short pause), on a
 *  window resize and on a full screen change. */
export function useSceneFit(boxRef, innerRef, deps) {
  const [fit, setFit] = useState({ s: 1, w: 0, h: 0, bw: 0, bh: 0 });
  const measure = useCallback(() => {
    const box = boxRef.current;
    const inner = innerRef.current;
    if (!box || !inner) return;
    const bw = box.clientWidth;
    const bh = box.clientHeight;
    if (!(bw > 0 && bh > 0)) return;
    // a layout that cuts something off (fixed columns, a table wider than its frame) loses to one where everything
    // shows; if every layout cuts, the scene gets the extra room
    inner.style.minWidth = '';
    const clips = clippers(inner);
    const best = bestFit(bw, bh, (width) => {
      inner.style.maxWidth = `${width}px`;
      return { w: inner.offsetWidth, h: inner.offsetHeight, cut: clippedBy(clips) };
    });
    inner.style.maxWidth = `${best.layout}px`;
    inner.style.minWidth = best.w > inner.offsetWidth ? `${best.w}px` : '';
    const next = { s: Math.round(best.s * 1000) / 1000, w: best.w, h: best.h, bw, bh };
    setFit((was) => (was.s === next.s && was.w === next.w && was.h === next.h && was.bw === bw && was.bh === bh ? was : next));
  }, [boxRef, innerRef]);
  useLayoutEffect(() => {
    const box = boxRef.current;
    const inner = innerRef.current;
    if (!box || !inner) return undefined;
    let ro = null;
    if (typeof ResizeObserver !== 'undefined') {
      ro = new ResizeObserver(() => measure());
      ro.observe(box);
      ro.observe(inner);
    }
    // the scene's words or parts changed without its box changing size (a longer address, a new row in a fixed-width
    // column): measure again once things settle, so nothing new is cut off
    let mo = null;
    let timer = 0;
    if (typeof MutationObserver !== 'undefined') {
      mo = new MutationObserver(() => {
        clearTimeout(timer);
        timer = setTimeout(measure, MUTATION_MS);
      });
      mo.observe(inner, { childList: true, subtree: true, characterData: true });
    }
    window.addEventListener('resize', measure);
    document.addEventListener('fullscreenchange', measure);
    return () => {
      ro?.disconnect();
      mo?.disconnect();
      clearTimeout(timer);
      window.removeEventListener('resize', measure);
      document.removeEventListener('fullscreenchange', measure);
    };
  }, [boxRef, innerRef, measure]);
  useLayoutEffect(() => { measure(); }, deps); // eslint-disable-line react-hooks/exhaustive-deps
  return fit;
}

/** Pointer presses on these inside the scene belong to them, not to dragging the scene. */
const CONTROLS = 'button, a, input, select, textarea, [role="separator"], [role="tab"], [contenteditable]:not([contenteditable="false"])';

/** The scene's box: the fit scale times the zoom, centred, moved by the pan; Ctrl + wheel zooms; dragging pans when
 *  zoomed in. */
export function FitStage({ view, refit, label, children }) {
  const box = useRef(null);
  const inner = useRef(null);
  const fit = useSceneFit(box, inner, [refit, view.split]);
  const { zoom, setZoom, setPan } = view;
  const pan = clampPan(view.pan, fit, zoom);
  const S = fit.s * zoom;
  const x = (fit.bw - fit.w * S) / 2 + pan.x;
  const y = (fit.h * S <= fit.bh ? 0 : (fit.bh - fit.h * S) / 2) + pan.y; // top when it fits, centred when zoomed past the box
  const fitRef = useRef(fit);
  fitRef.current = fit;
  useEffect(() => {
    const el = box.current;
    if (!el) return undefined;
    const onWheel = (e) => {
      if (!e.ctrlKey) return;
      e.preventDefault();
      setZoom((z) => z + (e.deltaY < 0 ? WHEEL_STEP : -WHEEL_STEP));
    };
    el.addEventListener('wheel', onWheel, { passive: false });
    return () => el.removeEventListener('wheel', onWheel);
  }, [setZoom]);
  const drag = useRef(null);
  const zoomed = zoom > 1;
  return (
    <div className="cx-fs2-stage" ref={box} data-testid="cx-fs2-stage" data-zoomed={zoomed || undefined} aria-label={label} role="region"
      onPointerDown={(e) => {
        if (!zoomed || e.button > 0 || e.target.closest?.(CONTROLS)) return;
        drag.current = { x: e.clientX, y: e.clientY, pan };
        e.currentTarget.setPointerCapture?.(e.pointerId);
      }}
      onPointerMove={(e) => {
        const d = drag.current;
        if (!d) return;
        setPan(clampPan({ x: d.pan.x + e.clientX - d.x, y: d.pan.y + e.clientY - d.y }, fitRef.current, zoom));
      }}
      onPointerUp={() => { drag.current = null; }}
      onPointerCancel={() => { drag.current = null; }}>
      <div className="cx-fs2-inner" ref={inner} data-fs2-scale={round2(S)} data-testid="cx-fs2-inner"
        style={{ transform: `translate(${Math.round(x)}px, ${Math.round(y)}px) scale(${S})` }}>
        {children}
      </div>
    </div>
  );
}

/* ---------- the layout ---------- */
const lessonNo = (l) => (l ? `${l.chapter}.${l.n}` : '');

function TopBar({ t, lesson, course, parts, part, bar, go, partName, stepText, focus, setFocus, full, onExit }) {
  const lockedWhy = (k) => (k === 'try' ? t('cx.tryLocked') : k === 'practise' ? t('cx.practiseLocked') : '');
  return (
    <header className="cx-fs2-top" data-testid="cx-fs2-top">
      <nav aria-label={t('cx.crumbs')} className="cx-fs2-crumbs-nav">
        <ol className="cx-fs2-crumbs" data-testid="cx-fs2-crumbs">
          <li><Link to={coursePath(course.id)}>{course.title}</Link></li>
          <li aria-current="page"><IcChevronRight size={14} className="cx-sep" /><span className="cx-fs2-lname">{lessonNo(lesson)} {lesson.title}</span></li>
        </ol>
      </nav>
      <div className="cx-fs2-seg" role="group" aria-label={t('cx.lessonSteps')} data-testid="cx-fs2-seg">
        {parts.map((k, n) => {
          const open = bar[k].open;
          return (
            <button key={k} type="button" className="cx-fs2-segbtn" aria-current={part === k ? 'step' : undefined} aria-disabled={!open || undefined}
              data-done={bar[k].done || undefined} title={open ? partName(k) : lockedWhy(k)} onClick={() => open && go(k)} data-testid={`cx-seg-${k}`}>
              <span className="cx-fs2-segn">{bar[k].done ? <IcCheck size={12} label={t('cx.doneMark')} /> : n + 1}</span>
              <span className="cx-fs2-segl">{partName(k)}</span>
            </button>
          );
        })}
      </div>
      <div className="cx-fs2-tools">
        {stepText && <span className="cx-fs2-stepof small muted" data-testid="cx-fs2-stepof">{stepText}</span>}
        <button type="button" className="btn btn-outline cx-tool" aria-pressed={focus} title={t('cx.focusKey')} aria-label={focus ? t('cx.focusExit') : t('cx.focusMode')} onClick={() => setFocus(!focus)} data-testid="cx-focus">
          {focus ? <IcX size={16} /> : <IcFocus size={16} />}<span className="cx-fs2-tl">{focus ? t('cx.focusExit') : t('cx.focusMode')}</span>
        </button>
        <button type="button" className="btn btn-ink cx-tool" title={t('cx.fullExit')} aria-label={t('cx.fullExit')} onClick={onExit} data-testid="cx-full" data-full={full || undefined}>
          {full ? <IcMinimize size={16} /> : <IcMaximize size={16} />}<span className="cx-fs2-tl">{t('cx.fullExit')}</span>
        </button>
      </div>
    </header>
  );
}

/** A round icon button of the pill: title and aria-label always. */
const Ib = ({ label, onClick, disabled, children, ink, id, pressed }) => (
  <button type="button" className={`cx-fs2-ib${ink ? ' cx-fs2-ink' : ''}`} title={label} aria-label={label} onClick={onClick} disabled={disabled} aria-pressed={pressed} data-testid={id}>{children}</button>
);

function ZoomTools({ t, view }) {
  return (
    <>
      <span className="cx-fs2-sep" aria-hidden="true" />
      <Ib label={t('cx.zoomOut')} onClick={() => view.setZoom((z) => z - ZOOM_STEP)} disabled={view.zoom <= ZOOM_MIN} id="cx-zoom-out"><IcMinus size={16} /></Ib>
      <Ib label={t('cx.zoomFit')} onClick={view.fitNow} id="cx-zoom-fit"><IcMaximize size={16} /></Ib>
      <Ib label={t('cx.zoomIn')} onClick={() => view.setZoom((z) => z + ZOOM_STEP)} disabled={view.zoom >= ZOOM_MAX} id="cx-zoom-in"><IcPlus size={16} /></Ib>
      <span className="cx-fs2-zoomn xs muted" aria-live="polite" title={t('cx.zoomNow', { n: Math.round(view.zoom * 100) })} data-testid="cx-zoom-now">{Math.round(view.zoom * 100)}%</span>
    </>
  );
}

function WatchV2({ t, lesson, states, p, dispatch, useWatch, view, go, partName, watched, bar }) {
  const { step, n, g, v, scene, guess } = useWatch({ lesson, states, p, dispatch, t });
  const last = p.step === n - 1;
  const toTry = last && watched;
  return (
    <>
      <div className="cx-fs2-mid cx-fs2-split" style={{ '--cx-split': `${view.split}%` }} data-testid="cx-fs2-mid">
        <section className="cx-fs2-text" aria-labelledby="cx-step-title" data-testid="cx-fs2-text">
          <div className="cx-step-head">
            <span className={`cx-label cx-label-${step.label}`} data-testid="cx-label">{LABELS[step.label]}</span>
          </div>
          <h2 className="cx-step-title" id="cx-step-title">{step.title}</h2>
          <p className="cx-narration" aria-live="polite" data-testid="cx-text">{step.text}</p>
          {step.where?.length > 0 && (
            <section className="dx-where" data-testid="dx-where">
              <h3 className="dx-h">{t('dx.where')}</h3>
              <ul>{step.where.map((w) => <li key={w}>{w}</li>)}</ul>
            </section>
          )}
          {guess}
          {g && !v && <p className="xs muted cx-wait" data-testid="cx-wait">{t('cx.answerFirst')}</p>}
          {toTry && lesson.recap?.length > 0 && (
            <section className="cx-fs2-recap" data-testid="cx-recap">
              <h3 className="dx-h">{t('cx.recap')}</h3>
              <ul>{lesson.recap.map((r) => <li key={r}><IcCheckCircle size={16} /><span>{r}</span></li>)}</ul>
            </section>
          )}
        </section>
        <Divider value={view.split} onChange={view.setSplit} label={t('cx.divider')} />
        <FitStage view={view} refit={`${p.step}:${p.run}`} label={t('cx.sceneBox')}>{scene}</FitStage>
      </div>
      <footer className="cx-fs2-bar" data-testid="cx-fs2-bar">
        <ol className="cx-fs2-dots" aria-label={t('cx.steps')}>
          {chips(p, lesson).map((c) => (
            <li key={c.n}>
              <button type="button" className="cx-fs2-dot" data-state={c.state} aria-current={c.state === 'now' ? 'step' : undefined} disabled={!c.clickable}
                onClick={() => dispatch({ type: 'go', to: c.n - 1 })} title={lesson.steps[c.n - 1]?.title || ''} aria-label={t('cx.step', { n: c.n, m: n })} data-testid={`cx-dot-${c.n}`} />
            </li>
          ))}
        </ol>
        <div className="cx-fs2-pill" role="toolbar" aria-label={t('cx.steps')} data-testid="cx-fs2-pill">
          <Ib label={t('cx.back')} onClick={() => dispatch({ type: 'back' })} disabled={!canBack(p)} id="cx-back"><IcArrowLeft size={16} /></Ib>
          {p.auto
            ? <Ib label={t('cx.pause')} onClick={() => dispatch({ type: 'stop' })} id="cx-pause"><IcPause size={16} /></Ib>
            : <Ib label={t('cx.playAll')} onClick={() => dispatch({ type: 'playAll' })} id="cx-playall"><IcPlay size={16} /></Ib>}
          <Ib label={t('cx.replay')} onClick={() => dispatch({ type: 'replay' })} id="cx-replay"><IcRefresh size={16} /></Ib>
          {toTry
            ? <button type="button" className="btn btn-ink cx-fs2-next" onClick={() => go('try')} disabled={!bar.try?.open} data-testid="cx-to-try">{t('cx.nextTo', { s: partName('try') })}<IcArrowRight size={16} /></button>
            : <Ib label={g && !v ? t('cx.answerFirst') : t('cx.nextStep')} ink onClick={() => dispatch({ type: 'next' })} disabled={!canNext(p, lesson)} id="cx-next"><IcArrowRight size={16} /></Ib>}
          <ZoomTools t={t} view={view} />
        </div>
        <span className="cx-fs2-barend" aria-hidden="true" />
      </footer>
    </>
  );
}

function PartV2({ t, part, parts, bar, go, partName, partEl, next, course }) {
  const i = parts.indexOf(part);
  const prev = parts[i - 1];
  const after = parts[i + 1];
  const locked = after && !bar[after].open;
  return (
    <>
      <div className="cx-fs2-mid cx-fs2-part" data-testid="cx-fs2-mid">{partEl}</div>
      <footer className="cx-fs2-bar" data-testid="cx-fs2-bar">
        <span className="cx-fs2-barend" aria-hidden="true" />
        <div className="cx-fs2-pill cx-fs2-partnav" data-testid="cx-fs2-pill">
          {prev && <button type="button" className="btn btn-outline" onClick={() => go(prev)} data-testid="cx-v2-back"><IcArrowLeft size={16} />{t('cx.backTo', { s: partName(prev) })}</button>}
          {after && (
            <button type="button" className="btn btn-ink" aria-disabled={locked || undefined} title={locked ? (after === 'practise' ? t('cx.practiseLocked') : t('cx.tryLocked')) : undefined}
              onClick={() => !locked && go(after)} data-testid="cx-v2-next">
              {locked && <IcLock size={14} />}{t('cx.nextTo', { s: partName(after) })}<IcArrowRight size={16} />
            </button>
          )}
          {!after && (next
            ? <Link className="btn btn-ink" to={lessonPath(course.id, next.id)} title={next.title} data-testid="cx-v2-next-lesson">{t('cx.nextLessonN', { n: lessonNo(next) })}<IcArrowRight size={16} /></Link>
            : <Link className="btn btn-ink" to={coursePath(course.id)} data-testid="cx-v2-next-lesson">{t('cx.backCourse')}</Link>)}
        </div>
        <span className="cx-fs2-barend" aria-hidden="true" />
      </footer>
    </>
  );
}

export default function LessonFullV2(props) {
  const { t, lesson, part, p, uid } = props;
  const view = useFs2View(uid);
  const stepText = part === 'watch' ? t('cx.step', { n: p.step + 1, m: lesson.steps.length }) : '';
  return (
    <div className="cx-fs2" data-testid="cx-fs2" data-part={part} data-full={props.full || undefined}>
      <TopBar {...props} stepText={stepText} />
      {part === 'watch' ? <WatchV2 {...props} view={view} /> : <PartV2 {...props} />}
    </div>
  );
}
