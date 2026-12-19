// SQL course mode on a computer at medium widths (PR SCF-2): the numbers and rules that keep the video from being
// squeezed, kept here so they can be tested. The course mode (its course menu and the Video screen) uses them; MeLayout
// (the dashboard menu) has NARROW_QUERY written out (the course page budget has no room for one more shared file; a
// test keeps the two the same).
//   1. Narrow window: with the dashboard menu open (248 px) and the course menu open (300 px) the item would get less
//      than NARROW_CONTENT px, so the course menu closes and the dashboard menu folds to icons by themselves. That is
//      an automatic state, not the student's saved choice: their saved "Collapse menu" / course menu choice is kept for
//      wider windows. Opened again here, the course menu stays open for this browser session and the dashboard menu
//      while the student is in the course (MeLayout's page fold, as on a practice problem).
//   2. Video + playground: when the Video screen is narrower than STACK_BELOW px, the playground goes under the video
//      (as on a phone), so the video is never squeezed beside it.

export const MAIN_MENU_W = 248; // .app-shell --app-side-w (styles/app-shell.css)
export const COURSE_MENU_W = 300; // .cm-side (mode.css)
export const PHONE_MAX = 899; // phones: the menus are drawers there and the video already stacks
export const NARROW_CONTENT = 900;
export const STACK_BELOW = 1100;

/** A computer window too narrow for both menus open beside the item. */
export const isNarrowCourse = (winW) => winW > PHONE_MAX && winW - MAIN_MENU_W - COURSE_MENU_W < NARROW_CONTENT;
/** The same as a media query (for useMedia): from 900 px up to 1447 px. */
export const NARROW_QUERY = `(min-width: ${PHONE_MAX + 1}px) and (max-width: ${MAIN_MENU_W + COURSE_MENU_W + NARROW_CONTENT - 1}px)`;

/** Video + playground: the playground goes under the video below STACK_BELOW px of screen width (phones always). */
export const isVideoStacked = (screenW, phone = false) => !!phone || (screenW > 0 && screenW < STACK_BELOW);

/**
 * Whether a menu shows open. `saved`: the student's saved choice (open = true). `narrow`: the window is narrow
 * (isNarrowCourse). `session`: what the student chose while narrow in this browser session (true, false or null).
 */
export const menuOpen = (saved, narrow, session) => {
  if (!narrow) return !!saved;
  return session === true || session === false ? session : false;
};

/** This session's choice made while narrow: true, false or null (none yet). */
export function readSessionChoice(key) {
  try { const v = sessionStorage.getItem(key); return v === '1' ? true : v === '0' ? false : null; } catch { return null; }
}
export function saveSessionChoice(key, v) {
  try { sessionStorage.setItem(key, v ? '1' : '0'); } catch { /* private window: this visit only */ }
}

/**
 * The poster title's font size (px) that fits: the largest whole size from `max` down to `min` for which
 * `fits(size)` says the title fits its box (by width and height, at most 3 lines). Binary search; `min` when none fits.
 */
export function fitFont(fits, { min = 11, max = 34 } = {}) {
  let lo = Math.ceil(min);
  let hi = Math.floor(max);
  if (fits(hi)) return hi;
  let best = lo;
  while (lo <= hi) {
    const mid = Math.floor((lo + hi) / 2);
    if (fits(mid)) { best = mid; lo = mid + 1; } else hi = mid - 1;
  }
  return best;
}
export const POSTER_LINES = 3;
/** One measurement of the poster at one font size: the title no wider than its box, on at most POSTER_LINES lines,
 *  and everything on the poster inside it (nothing cut at the top or the bottom). */
export const titleFits = ({ titleW, titleScrollW, titleH, lineH, boxH, boxScrollH }) =>
  titleScrollW <= titleW + 1 && titleH <= lineH * POSTER_LINES + 1 && boxScrollH <= boxH + 1;
