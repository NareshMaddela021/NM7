// SQL course mode: a row of tabs that is wider than its box (the coding question's Description, Tutorial, Hints,
// Discuss, My submissions on a phone) scrolls sideways, and a fade at the edge shows there is more that way.
// useEdgeFade(ref) keeps data-fade on the row: "end" (more to the right), "start" (more to the left), "start end"
// (both) or nothing (everything in sight); mode.css draws the fade from it.
import { useEffect } from 'react';

/** The fade a row needs now: '', 'start', 'end' or 'start end'. */
export function fadeOf(el) {
  if (!el) return '';
  const room = el.scrollWidth - el.clientWidth;
  if (room <= 1) return '';
  const left = el.scrollLeft > 1;
  const right = el.scrollLeft < room - 1;
  return [left && 'start', right && 'end'].filter(Boolean).join(' ');
}

/** Keeps data-fade on the row in ref; `picked` (the selected tab) brings that tab into sight after it is drawn (a
 *  picked tab is bold, so a little wider) and works the fade out again; `drawn` changes when the row is drawn anew. */
export function useEdgeFade(ref, picked, drawn) {
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    showTab(el.querySelector('[aria-selected="true"]'));
    const f = fadeOf(el);
    if (f) el.setAttribute('data-fade', f); else el.removeAttribute('data-fade');
  }, [ref, picked, drawn]);
  useEffect(() => {
    const el = ref.current;
    if (!el) return undefined;
    const set = () => {
      const f = fadeOf(el);
      if (f) el.setAttribute('data-fade', f); else el.removeAttribute('data-fade');
    };
    set();
    el.addEventListener('scroll', set, { passive: true });
    window.addEventListener('resize', set);
    const ro = typeof ResizeObserver === 'function' ? new ResizeObserver(set) : null;
    ro?.observe(el);
    return () => { el.removeEventListener('scroll', set); window.removeEventListener('resize', set); ro?.disconnect(); };
  }, [ref, drawn]);
}

/** Brings a tab the student picked fully into sight inside its row (never scrolls the page). */
export function showTab(btn) {
  const row = btn?.parentElement;
  if (!row) return;
  const a = row.getBoundingClientRect();
  const b = btn.getBoundingClientRect();
  if (b.left < a.left) row.scrollLeft -= a.left - b.left + 16;
  else if (b.right > a.right) row.scrollLeft += b.right - a.right + 16;
}
