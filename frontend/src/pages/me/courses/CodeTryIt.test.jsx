// @vitest-environment happy-dom
// nm7 Courses, DSA visually, Try it: it starts in the student's coding language (the one picked on Coding practice),
// with the lesson's starter (the classic bug) in the editor and the shown tests listed with "plus N hidden tests". The
// runner is the coding practice one (stubbed here: it answers at once by running the JavaScript for real, or says
// "coming soon" for Java and C++ while nm7's code runner is off). A wrong run marks the failed tests, says how many
// hidden tests passed and gives the classic bug's hint; after 2 wrong runs Show the answer appears; every test passing
// says Correct and tells the page, which opens Practise. Changing the language here changes it for Coding practice too.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { ct } from '../../../lib/lessons/strings';
import { camel } from '../../../lib/coding/langs';
import { readPrefs, writePrefs, DEFAULTS } from '../../../lib/practicePrefs';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
vi.mock('../../../lib/coding/run', async (orig) => ({ ...(await orig()), warmUp: () => {} }));
const { default: CodeTryIt } = await import('./CodeTryIt');
const { default: lesson } = await import('../../../content/courses/dsa/lessons/dsa-1-1.json');

const t = ct('en');
const seen = { code: null, lang: null };
const Editor = ({ files, onChange }) => <textarea data-testid="editor-stub" value={files[0].text} onChange={(e) => onChange(files[0].name, e.target.value)} />;
/** The coding practice runner, stubbed: JavaScript really runs on the cases; Java and C++ are "coming soon". */
const run = ({ lang, code, cases }) => {
  seen.code = code;
  seen.lang = lang;
  if (lang !== 'javascript') return { done: Promise.resolve({ status: 'soon' }), stop() {} };
  const fn = new Function(`${code}\nreturn ${camel(lesson.tryIt.fn)};`)();
  const out = cases.map((c) => {
    const got = JSON.stringify(fn(...c.args.map((a) => JSON.parse(a))));
    return { ok: got === JSON.stringify(JSON.parse(c.expected)), got, error: '' };
  });
  return { done: Promise.resolve({ status: 'ok', cases: out }), stop() {} };
};
let host; let root;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
const click = async (id) => { await act(async () => { q(id).click(); }); };
const show = (props = {}) => act(() => { root.render(<CodeTryIt lesson={lesson} t={t} Editor={Editor} run={run} {...props} />); });

beforeEach(() => {
  try { localStorage.clear(); } catch { /* none */ }
  host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('DSA Try it', () => {
  it('starts in my coding language with the starter, the shown tests and the hidden count', async () => {
    writePrefs({ ...DEFAULTS, lang: 'javascript' });
    show();
    expect(q('dx-try-lang').value).toBe('javascript');
    expect(q('editor-stub').value).toBe(lesson.tryIt.starter.javascript);
    expect(host.querySelectorAll('.dx-case')).toHaveLength(lesson.tryIt.tests.length);
    expect(q('dx-case-0').textContent).toContain('nums = [4,7,2,7], target = 7');
    expect(q('dx-hidden').textContent).toBe(`Plus ${lesson.tryIt.hidden.length} hidden tests, checked when you run.`);
  });

  it('a wrong run: failed tests, the hidden tally and the classic bug hint; then Show the answer and Correct', async () => {
    writePrefs({ ...DEFAULTS, lang: 'javascript' });
    const onSolved = vi.fn();
    show({ onSolved });
    await click('cx-run');
    expect(q('dx-case-0').dataset.ok).toBe('false');
    expect(q('dx-case-0').textContent).toContain('-1');
    expect(q('cx-try-hint').textContent).toBe(lesson.tryIt.hints[0].text);
    expect(q('dx-hidden').textContent).toMatch(/^Hidden tests: \d of 5 passed\.$/);
    expect(q('cx-show-answer')).toBeNull();
    await click('cx-run');
    await click('cx-show-answer');
    expect(q('editor-stub').value).toBe(lesson.tryIt.solution.javascript);
    expect(onSolved).not.toHaveBeenCalled();
    await click('cx-run');
    expect(q('cx-try-right').textContent).toBe('Correct. Practise is open now.');
    expect(q('dx-tally').textContent).toBe('8 of 8 tests passed');
    expect(q('dx-hidden').textContent).toBe('Hidden tests: 5 of 5 passed.');
    expect(onSolved).toHaveBeenCalledWith(2);
  });

  it('Java and C++: each language keeps its own starter, and runs say coming soon while the runner is off', async () => {
    show();
    expect(q('dx-try-lang').value).toBe('python'); // the default coding language
    await act(async () => {
      const sel = q('dx-try-lang');
      sel.value = 'java';
      sel.dispatchEvent(new Event('change', { bubbles: true }));
    });
    expect(readPrefs().lang).toBe('java'); // the same choice as Coding practice
    expect(q('editor-stub').value).toBe(lesson.tryIt.starter.java);
    await click('cx-run');
    expect(seen.lang).toBe('java');
    expect(q('dx-try-status').textContent).toContain('coming soon');
    expect(q('cx-try-right')).toBeNull();
  });

  it('Hint shows the lesson hint any time', async () => {
    show();
    await click('cx-hint');
    expect(q('cx-hint-text').textContent).toBe(lesson.tryIt.hint);
  });
});
