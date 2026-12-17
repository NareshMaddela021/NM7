// nm7 Courses, the lesson page's view tools (PR L), shared by every course's lesson (they all use LessonPage's Step
// through):
// - Focus mode (the lesson toolbar's button or the F key): the dashboard top bar, the side menu, the phone tabs, the
//   breadcrumb and the lesson title hide (a class on <body>, styles/courses.css), the lesson takes the full width and
//   the words, tables and scenes get bigger (the --cx-fs size and a zoom on the scene, not a transform). Exit focus or
//   Esc leaves it. The choice is remembered per student in this browser (localStorage, the key carries the account id;
//   every read and write is wrapped, so a private window just doesn't remember).
// - Full screen: requestFullscreen on the lesson; Esc (the browser's own) leaves it. A browser that refuses or has no
//   full screen gets focus mode instead.
// - Fit to step: Step through's box is as tall as the step on screen, measured (ResizeObserver) on every change, step,
//   window resize and full screen change, and the height moves in about 0.35 s (none with prefers-reduced-motion).
// - Keys: F, Esc, Left and Right arrows (Back / Next step) are ignored while typing (inputs, the Try it editors, the
//   practice terminal, the live sheet) and on controls that use the arrows themselves.
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';

export const FOCUS_KEY = 'nm7-lesson-focus';
export const BODY_CLASS = 'cx-focus-on';
/** The remembered choice's key: one per student (the account id) where it is known. */
export const focusKey = (uid) => (uid ? `${FOCUS_KEY}:${uid}` : FOCUS_KEY);
export const readFocus = (uid) => {
  try { return localStorage.getItem(focusKey(uid)) === '1'; } catch { return false; }
};
export const saveFocus = (uid, v) => {
  try { localStorage.setItem(focusKey(uid), v ? '1' : '0'); } catch { /* private window: not remembered */ }
};

/** Where keys belong to what has focus: typing places (fields, the code editors, the practice terminal, the live sheet)
 *  and controls that move with the arrow keys themselves (a slider, a drag handle, tabs, lists). */
export const TYPING = [
  'input', 'textarea', 'select', '[contenteditable]:not([contenteditable="false"])',
  '[role="textbox"]', '[role="combobox"]', '[role="listbox"]', '[role="slider"]', '[role="separator"]', '[role="tab"]', '[role="menu"]',
  '.monaco-editor', '.cm-editor', '.cx-try-editor', '.pp-pane', '.xterm', '.gx-term', '.xl-live', '.cx-pg-side',
].join(', ');
export const typingIn = (el) => !!(el && typeof el.closest === 'function' && el.closest(TYPING));

const reduced = () => typeof window !== 'undefined' && !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;

/** Focus mode, remembered per student; while on, <body> carries BODY_CLASS (the frame's bars hide). */
export function useFocusMode(uid) {
  const [focus, setFocusState] = useState(() => readFocus(uid));
  const setFocus = useCallback((v) => {
    setFocusState((was) => {
      const next = typeof v === 'function' ? v(was) : v;
      saveFocus(uid, next);
      return next;
    });
  }, [uid]);
  useEffect(() => {
    if (!focus || typeof document === 'undefined') return undefined;
    document.body.classList.add(BODY_CLASS);
    return () => document.body.classList.remove(BODY_CLASS);
  }, [focus]);
  return [focus, setFocus];
}

/** PR L7, the lesson playlist: [open, setOpen, phone]. On a computer it is open unless the student hid it (remembered
 *  in this browser); on a phone (under 900 px) it starts closed and slides in from the Lessons button. */
const PL_KEY = 'nm7-lesson-playlist-v1';
const PHONE_Q = '(max-width: 899px)';
const isPhone = () => typeof window !== 'undefined' && !!window.matchMedia?.(PHONE_Q).matches;
export function usePlaylistOpen() {
  const [phone, setPhone] = useState(isPhone);
  const [wide, setWide] = useState(() => { try { return localStorage.getItem(PL_KEY) !== 'closed'; } catch { return true; } });
  const [slid, setSlid] = useState(false); // the phone's slide-in, never remembered
  useEffect(() => {
    const mq = typeof window !== 'undefined' ? window.matchMedia?.(PHONE_Q) : null;
    if (!mq) return undefined;
    const on = () => { setPhone(mq.matches); setSlid(false); };
    mq.addEventListener?.('change', on);
    return () => mq.removeEventListener?.('change', on);
  }, []);
  const setOpen = useCallback((v) => {
    if (phone) { setSlid(!!v); return; }
    setWide(!!v);
    try { localStorage.setItem(PL_KEY, v ? 'open' : 'closed'); } catch { /* this browser keeps nothing */ }
  }, [phone]);
  return [phone ? slid : wide, setOpen, phone];
}

/** Full screen for the lesson (`root`): { full, toggle }. `onFail` runs when the browser refuses or has no full screen. */
export function useLessonFullscreen(root, onFail) {
  // already full screen on mount: the lesson's wrapper stayed in full screen while the next lesson loaded (full screen v2)
  const [full, setFull] = useState(() => typeof document !== 'undefined' && !!root.current && document.fullscreenElement === root.current);
  const fail = useRef(onFail);
  fail.current = onFail;
  useEffect(() => {
    const f = () => setFull(!!root.current && document.fullscreenElement === root.current);
    document.addEventListener('fullscreenchange', f);
    return () => document.removeEventListener('fullscreenchange', f);
  }, [root]);
  const toggle = useCallback(() => {
    if (document.fullscreenElement) { document.exitFullscreen?.()?.catch?.(() => {}); return; }
    const el = root.current;
    if (!el || typeof el.requestFullscreen !== 'function') { fail.current?.(); return; }
    try {
      const p = el.requestFullscreen();
      if (p && typeof p.catch === 'function') p.catch(() => fail.current?.());
    } catch { fail.current?.(); }
  }, [root]);
  return { full, toggle };
}

/** Step through's box fits the step on screen: `inner` is measured and its height given to the box, again on every
 *  size change (ResizeObserver), on `step`, on a window resize and on a full screen change. Growing, the box clips
 *  for the 0.35 s it moves (`moving`), so nothing spills over the bar under it. Without ResizeObserver the box just
 *  takes its content's own height (no height is set). */
export function useFitHeight(inner, step) {
  const [h, setH] = useState(0);
  const [moving, setMoving] = useState(false);
  const last = useRef(0);
  const measure = useCallback(() => {
    const el = inner.current;
    if (!el || typeof ResizeObserver === 'undefined') return;
    const next = Math.ceil(el.getBoundingClientRect().height);
    if (Math.abs(next - last.current) < 1) return;
    if (last.current > 0 && next > last.current && !reduced()) setMoving(true);
    last.current = next;
    setH(next > 0 ? next : 0);
  }, [inner]);
  useLayoutEffect(() => {
    const el = inner.current;
    if (!el || typeof ResizeObserver === 'undefined') return undefined;
    const ro = new ResizeObserver(() => measure());
    ro.observe(el);
    window.addEventListener('resize', measure);
    document.addEventListener('fullscreenchange', measure);
    return () => {
      ro.disconnect();
      window.removeEventListener('resize', measure);
      document.removeEventListener('fullscreenchange', measure);
    };
  }, [inner, measure]);
  useLayoutEffect(() => { measure(); }, [step, measure]);
  useEffect(() => {
    if (!moving) return undefined;
    const id = setTimeout(() => setMoving(false), 400);
    return () => clearTimeout(id);
  }, [moving, h]);
  return { h, moving };
}
