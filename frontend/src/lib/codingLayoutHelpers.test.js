// The helpers behind the one coding layout: the editor settings store, the languages that run today, the course
// question's Previous / Next, the DSA course Description (3 examples, constraints) and the side menu folding.
import { beforeEach, describe, expect, it } from 'vitest';
import { EDITOR_DEFAULTS, cleanPrefs, prefsKey, readEditorPrefs, writeEditorPrefs } from './editorPrefs';
import { LANGS, BASICS_LANGS, pickerOptions, runnableLang } from './coding/langs';
import { constraintsOf, examplesFor, typeText } from './dsacourse/describe';
import { isCourseQuestion } from './practiceFit';
import { questionNav } from '../pages/me/courses/mode/items';

beforeEach(() => { try { localStorage.clear(); } catch { /* node */ } });

describe('editor settings', () => {
  it('keeps every value inside its allowed set', () => {
    expect(cleanPrefs({ fontSize: 30, tabSize: 3, theme: 'pink', autocomplete: 'yes', wordWrap: 0, split: 99, codeSplit: -4 }))
      .toEqual({ ...EDITOR_DEFAULTS, split: 70, codeSplit: 25 });
    expect(cleanPrefs(null)).toEqual(EDITOR_DEFAULTS);
    expect(cleanPrefs({ fontSize: 18, tabSize: 2, theme: 'dark', autocomplete: false, wordWrap: false })).toMatchObject({ fontSize: 18, tabSize: 2, theme: 'dark', autocomplete: false, wordWrap: false });
  });
  it('is kept per person', () => {
    expect(prefsKey('u1')).not.toBe(prefsKey('u2'));
    expect(prefsKey()).toMatch(/^nm7-editor-prefs-v1:/);
  });
  it('round-trips through storage when there is one', () => {
    if (typeof localStorage === 'undefined') return;
    writeEditorPrefs({ fontSize: 12, theme: 'dark' });
    expect(readEditorPrefs()).toMatchObject({ fontSize: 12, theme: 'dark', tabSize: EDITOR_DEFAULTS.tabSize });
  });
});

describe('languages that run today', () => {
  it('shows Java and C++ as coming soon and disabled; Python and JavaScript can be picked', () => {
    expect(pickerOptions(LANGS)).toEqual([
      { id: 'python', label: 'Python' },
      { id: 'javascript', label: 'JavaScript' },
      { id: 'java', label: 'Java (coming soon)', disabled: true },
      { id: 'cpp', label: 'C++ (coming soon)', disabled: true },
    ]);
    expect(pickerOptions(BASICS_LANGS).filter((o) => o.disabled).map((o) => o.label)).toEqual(['C (coming soon)', 'C++ (coming soon)', 'Java (coming soon)']);
  });
  it('falls back to a language that runs when a saved choice cannot run', () => {
    expect(runnableLang('java', ['python', 'javascript', 'java', 'cpp'])).toBe('python');
    expect(runnableLang('cpp', ['javascript', 'cpp'])).toBe('javascript');
    expect(runnableLang('javascript', ['python', 'javascript'])).toBe('javascript');
    expect(runnableLang('javascript', ['python'])).toBe('python');
  });
});

describe('course question Previous / Next', () => {
  const items = [
    { key: 'a', path: '/c/l?part=cheatsheet', title: 'Cheat sheet' },
    { key: 'b', path: '/c/l?part=practise', title: 'Coding Practice', lessonId: 'l', part: 'practise' },
    { key: 'c', path: '/c/l?part=assignment', title: 'Assignment', lessonId: 'l', part: 'assignment' },
    { key: 'd', path: '/c/m?part=watch', title: 'Next video' },
  ];
  const list = [{ id: 'q1', display: '1.1.1', title: 'One' }, { id: 'q2', display: '1.1.2', title: 'Two' }];
  it('steps through the questions, then out to the course units, so both buttons are always Previous / Next', () => {
    const first = questionNav(items, items[1], list, 0);
    expect(first.prev).toEqual({ path: '/c/l?part=cheatsheet', title: 'Cheat sheet' });
    expect(first.next.title).toBe('1.1.2 Two');
    const last = questionNav(items, items[1], list, 1);
    expect(last.prev.title).toBe('1.1.1 One');
    expect(last.next).toEqual({ path: '/c/l?part=assignment', title: 'Assignment' });
  });
  it('on the assignment: the course unit before and after (never Back)', () => {
    const nav = questionNav(items, items[2], [{ id: 'a1', display: 'Assignment 1.1', title: 'A' }], 0);
    expect(nav.prev.title).toBe('Coding Practice');
    expect(nav.next.title).toBe('Next video');
  });
});

describe('DSA course Description', () => {
  const q = {
    type: 'function', params: [{ name: 'a', type: 'long[]' }, { name: 'k', type: 'long' }], returns: 'long',
    tests: [[[[1, 2, 3], 1], 3], [[[], 0], 0], [[[5, -2], 2], 3], [[[9], 1], 9]],
    examples: [{ test: 0, why: 'The last one is 3.' }],
  };
  it('shows at least 3 examples: its own first, then more of its tests', () => {
    expect(examplesFor(q)).toEqual([{ test: 0, why: 'The last one is 3.' }, { test: 1, why: '' }, { test: 2, why: '' }]);
    expect(examplesFor({ ...q, examples: [{ test: 0 }, { test: 1 }, { test: 2 }, { test: 3 }] })).toHaveLength(4);
  });
  it('reads the constraints from the signature and the tests', () => {
    const c = constraintsOf(q);
    expect(c[0]).toBe('a is a list of whole numbers. In the tests it has 0 to 3 items. Values from -2 to 9.');
    expect(c[1]).toBe('k is a whole number. Values from 0 to 2.');
    expect(c).toContain('Return a whole number.');
    expect(c).toContain('Submit checks all 4 tests.');
    expect(constraintsOf({ type: 'program', tests: [{ in: '', out: 'x' }] })[1]).toBe('The tests give no input.');
  });
  it('names the types in words', () => {
    expect(typeText('string[][]')).toBe('a list of lists of strings');
    expect(typeText('long?[]')).toBe('a list of whole numbers (an item may be null)');
    expect(typeText('bool')).toBe('true or false');
  });
});

describe('side menu folding', () => {
  it('folds on an open course coding question or assignment, not on the list', () => {
    expect(isCourseQuestion('/me/courses/dsa/dsa-1-3', '?part=practise&q=2.3.1')).toBe(true);
    expect(isCourseQuestion('/me/courses/sql/sql-1-1', '?part=assignment&q=1.1.a')).toBe(true);
    expect(isCourseQuestion('/me/courses/dsa/dsa-1-3', '?part=practise')).toBe(false);
    expect(isCourseQuestion('/me/courses/dsa/dsa-1-3', '?part=cheatsheet&q=x')).toBe(false);
    expect(isCourseQuestion('/me/practice/coding/x', '?part=practise&q=1')).toBe(false);
  });
});
