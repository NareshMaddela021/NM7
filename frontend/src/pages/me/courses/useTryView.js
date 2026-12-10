// nm7 Courses, Try it (SQL and DSA): the practice editor's view tools on a lesson. Dark, font size and the layout are
// the practice pages' own choices (lib/practicePrefs, so a student's editor looks the same in practice and in a
// lesson); Full screen is the Try it card; Focus mode hides the lesson's tables or tests. Try it offers two layouts:
// Default (the editor on the left, the tables or tests and the results on the right) and Side by side (tables | editor
// | results). Any other remembered layout shows as Default here. Phones: no layouts, everything stacks.
import { useRef, useState } from 'react';
import { LAYOUTS, usePracticePrefs } from '../../../lib/practicePrefs';
import { useFullscreen, usePhone } from '../practice/problem/EditorTools';

export const TRY_LAYOUTS = LAYOUTS.filter((l) => l.id === 'default' || l.id === 'side');
export const tryLayout = (id) => (TRY_LAYOUTS.some((l) => l.id === id) ? id : 'default');

export function useTryView(t) {
  const [prefs, setPrefs] = usePracticePrefs();
  const phone = usePhone();
  const root = useRef(null);
  const [focus, setFocus] = useState(false);
  const [note, setNote] = useState('');
  const say = (text) => { setNote(text); if (text) setTimeout(() => setNote((n) => (n === text ? '' : n)), 4000); };
  const [full, fullscreen] = useFullscreen(root, () => say(t('cx.noFull')));
  const layout = phone ? 'default' : tryLayout(prefs.layout);
  const view = {
    dark: prefs.dark, fontSize: prefs.fontSize, setPrefs, phone, full, onFullscreen: fullscreen,
    layout, setLayout: (id) => setPrefs({ layout: id }), focus: focus && !phone, setFocus, layouts: TRY_LAYOUTS,
  };
  return { prefs, setPrefs, phone, root, view, note, say, layout, focus: focus && !phone, full };
}
