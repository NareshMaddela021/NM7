// nm7 Courses, the lesson page's Lesson info panel (Plan L), for every course: the right column (LessonSide: Your
// progress, the chapter's lessons, Key points) under a "Lesson info" header whose panel button closes it. Closed, a
// "Lesson info" button with the same icon sits by the level / minutes / points chips and opens it again.
// Screens 1200 px and wider: the panel is a column beside the lesson, open by default; the student's choice is
// remembered in this browser (localStorage, wrapped: a private window just doesn't remember). Narrower screens: it
// starts closed and slides in from the right over the page (fixed, about 300 px); the same button, Escape or a tap
// outside closes it. Opening moves focus to the close button, closing moves it back to the Lesson info button.
// prefers-reduced-motion: no slide (styles/courses.css).
import { useCallback, useEffect, useRef, useState } from 'react';
import { IcPanelRight } from '../../../components/icons';
import { useMedia } from '../../../lib/useMedia';

export const INFO_KEY = 'nm7-lesson-info';
export const WIDE = '(min-width: 1200px)';
const INFO_ID = 'cx-info';

const readOpen = () => {
  try { const v = localStorage.getItem(INFO_KEY); return v === '1' ? true : v === '0' ? false : null; } catch { return null; }
};
const saveOpen = (v) => {
  try { localStorage.setItem(INFO_KEY, v ? '1' : '0'); } catch { /* private window: not remembered */ }
};
// wide: the remembered choice, open when none; narrow: always starts closed (an overlay must not cover the lesson)
const startOpen = (wide) => wide && readOpen() !== false;

/** The panel's state for one lesson page: { open, wide, setOpen, hide } plus the refs focus moves between. */
export function useLessonInfo() {
  const wide = useMedia(WIDE);
  const [open, setOpenState] = useState(() => startOpen(wide));
  const btnRef = useRef(null);
  const closeRef = useRef(null);
  const focusTo = useRef(null); // after a toggle: 'panel' (its close button) or 'button' (Lesson info)
  useEffect(() => { setOpenState(startOpen(wide)); }, [wide]); // crossed 1200 px: dock or overlay rules again
  const setOpen = useCallback((v) => {
    focusTo.current = v ? 'panel' : 'button';
    setOpenState(v);
    if (wide) saveOpen(v); // only the column's choice is kept; the overlay is opened each time it is wanted
  }, [wide]);
  // focus mode (lessonFocus.js): closed for now, without changing the remembered choice or moving focus
  const hide = useCallback(() => setOpenState(false), []);
  useEffect(() => {
    const to = focusTo.current;
    focusTo.current = null;
    if (to === 'panel') closeRef.current?.focus();
    else if (to === 'button') btnRef.current?.focus();
  }, [open]);
  return { open, wide, setOpen, hide, btnRef, closeRef };
}

/** By the chips while the panel is closed: opens it. */
export function LessonInfoButton({ info, t }) {
  if (info.open) return null;
  return (
    <button ref={info.btnRef} type="button" className="btn btn-outline cx-info-btn" aria-label={t('cx.infoOpen')} aria-expanded="false" aria-controls={INFO_ID} onClick={() => info.setOpen(true)} data-testid="cx-info-open">
      <IcPanelRight size={16} /><span>{t('cx.info')}</span>
    </button>
  );
}

export default function LessonInfoPanel({ info, t, children }) {
  const { open, wide, setOpen } = info;
  const over = !wide;
  useEffect(() => {
    if (!over || !open) return undefined;
    const onKey = (e) => { if (e.key === 'Escape' && !e.defaultPrevented) setOpen(false); };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [over, open, setOpen]);
  return (
    <>
      <div id={INFO_ID} className="cx-info" role="region" aria-labelledby="cx-info-h" data-open={open ? 'true' : 'false'} data-mode={over ? 'over' : 'dock'} data-testid="cx-info">
        <div className="cx-info-head">
          <h2 className="cx-info-title" id="cx-info-h">{t('cx.info')}</h2>
          <button ref={info.closeRef} type="button" className="btn btn-ghost cx-info-close" aria-label={t('cx.infoClose')} title={t('cx.infoClose')} aria-expanded={open} aria-controls={INFO_ID} onClick={() => setOpen(false)} data-testid="cx-info-close">
            <IcPanelRight size={18} />
          </button>
        </div>
        {children}
      </div>
      {over && open && <button type="button" className="cx-info-scrim" aria-label={t('cx.infoClose')} tabIndex={-1} onClick={() => setOpen(false)} data-testid="cx-info-scrim" />}
    </>
  );
}
