// The practice problem page's settings, remembered per person in this browser: language, layout, the width of the
// question panel, dark editor and font size. Keyed by the signed-in user, so two people on one computer keep their own.
import { useCallback, useState } from 'react';
import { currentUser } from './auth';

export const LAYOUTS = [
  { id: 'default', label: 'Default', note: 'Question | code over tests' },
  { id: 'side', label: 'Side by side', note: 'Question | code | tests' },
  { id: 'notes', label: 'Note-taking', note: 'Question | code | notes over tests' },
  { id: 'debug', label: 'Debug', note: 'Question | code | debug over tests' },
];
export const FONT_SIZES = [12, 13, 14, 15, 16, 18, 20];
export const DEFAULTS = { lang: 'python', layout: 'default', split: 42, dark: false, fontSize: 14 };

const key = () => `nm7-practice-prefs-v1:${currentUser()?.id || 'guest'}`;

export function readPrefs() {
  try {
    const v = JSON.parse(localStorage.getItem(key()) || '{}');
    return { ...DEFAULTS, ...(v && typeof v === 'object' ? v : {}) };
  } catch { return { ...DEFAULTS }; }
}

export function writePrefs(v) {
  try { localStorage.setItem(key(), JSON.stringify(v)); } catch { /* private mode: not remembered */ }
}

/** [prefs, set(patch)] — every change is remembered. */
export function usePracticePrefs() {
  const [prefs, setPrefs] = useState(readPrefs);
  const set = useCallback((patch) => setPrefs((p) => { const n = { ...p, ...patch }; writePrefs(n); return n; }), []);
  return [prefs, set];
}

/** The split (question panel width in %) kept between 25 and 70. */
export const clampSplit = (n) => Math.min(70, Math.max(25, Math.round(Number(n) || DEFAULTS.split)));
