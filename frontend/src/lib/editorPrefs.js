// The code editor's settings on every coding question (Practice, the course coding questions and assignments), kept per
// person in this browser (localStorage, keyed by the signed-in user): font size, tab size, theme, auto-complete and word
// wrap, the Layouts choice (Default, Side by side, Note-taking, Debug), plus the two drag handles of the coding layout (the problem | code split and the editor | testcase split).
// One store for all coding pages, so a setting made on one question is the same on the next.
import { useCallback, useEffect, useState } from 'react';
import { currentUser } from './auth';
import { LAYOUTS, readPrefs } from './practicePrefs';

export const FONT_SIZES = [12, 13, 14, 15, 16, 17, 18];
export const TAB_SIZES = [2, 4];
export const THEMES = ['dark', 'light'];
/** split: the problem pane's width (% of the layout); codeSplit: the editor's share (%) of the editor + testcase height. */
export const EDITOR_DEFAULTS = { fontSize: 14, tabSize: 4, theme: 'light', autocomplete: true, wordWrap: true, split: 42, codeSplit: 64, layout: 'default' };
export const LAYOUT_IDS = LAYOUTS.map((l) => l.id);
export const SPLIT = { min: 25, max: 70, def: EDITOR_DEFAULTS.split, step: 2 };
export const CODE_SPLIT = { min: 25, max: 85, def: EDITOR_DEFAULTS.codeSplit, step: 2 };

const EVENT = 'nm7-editor-prefs';
export const prefsKey = (uid = currentUser()?.id) => `nm7-editor-prefs-v1:${uid || 'guest'}`;

const num = (v, list, def) => (list.includes(Number(v)) ? Number(v) : def);
const range = (v, { min, max, def }) => {
  const n = Number(v);
  return v === null || v === '' || !Number.isFinite(n) ? def : Math.min(max, Math.max(min, Math.round(n)));
};

/** Any stored value made safe: unknown keys dropped, every value in its allowed set. */
export function cleanPrefs(v) {
  const o = v && typeof v === 'object' ? v : {};
  return {
    fontSize: num(o.fontSize, FONT_SIZES, EDITOR_DEFAULTS.fontSize),
    tabSize: num(o.tabSize, TAB_SIZES, EDITOR_DEFAULTS.tabSize),
    theme: THEMES.includes(o.theme) ? o.theme : EDITOR_DEFAULTS.theme,
    autocomplete: typeof o.autocomplete === 'boolean' ? o.autocomplete : EDITOR_DEFAULTS.autocomplete,
    wordWrap: typeof o.wordWrap === 'boolean' ? o.wordWrap : EDITOR_DEFAULTS.wordWrap,
    split: range(o.split, SPLIT),
    codeSplit: range(o.codeSplit, CODE_SPLIT),
    layout: LAYOUT_IDS.includes(o.layout) ? o.layout : EDITOR_DEFAULTS.layout,
  };
}

export function readEditorPrefs() {
  try {
    const v = JSON.parse(localStorage.getItem(prefsKey()) || '{}');
    // the layout picked on the Practice page before this store had one is kept
    const old = v && typeof v === 'object' && !('layout' in v) ? { layout: readPrefs().layout } : {};
    return cleanPrefs({ ...old, ...v });
  } catch { return { ...EDITOR_DEFAULTS }; }
}

export function writeEditorPrefs(v) {
  const clean = cleanPrefs(v);
  try { localStorage.setItem(prefsKey(), JSON.stringify(clean)); } catch { /* private mode: not remembered */ }
  try { window.dispatchEvent(new Event(EVENT)); } catch { /* no window */ }
  return clean;
}

/** [prefs, set(patch)]: every change is remembered at once and reaches every open coding layout. */
export function useEditorPrefs() {
  const [prefs, setPrefs] = useState(readEditorPrefs);
  useEffect(() => {
    const again = () => setPrefs(readEditorPrefs());
    window.addEventListener(EVENT, again);
    window.addEventListener('storage', again);
    return () => { window.removeEventListener(EVENT, again); window.removeEventListener('storage', again); };
  }, []);
  const set = useCallback((patch) => setPrefs((p) => writeEditorPrefs({ ...p, ...patch })), []);
  return [prefs, set];
}
