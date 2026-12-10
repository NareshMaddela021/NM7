// Practice problem page 2.0: two panels, the left tabs, the language picker, layouts, Run / Submit / Debug.
import { describe, expect, it, vi } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { Hints } from './problem/Question';
import { headline } from './problem/TestPanel';
import { LAYOUTS, clampSplit, DEFAULTS } from '../../../lib/practicePrefs';
import { TOPICS, nextTopicStart } from '../../../lib/coding';

vi.mock('../../playground/CodeEditor', () => ({ default: () => <div data-testid="code-editor" /> }));
const { default: Problem } = await import('./Problem');

const draw = (id) => renderToStaticMarkup(
  <MemoryRouter initialEntries={[`/me/practice/coding/${id}`]}>
    <Routes><Route path="/me/practice/coding/:id" element={<Problem />} /></Routes>
  </MemoryRouter>,
);

describe('practice problem page 2.0', () => {
  it('shows the question tabs, the language picker and the buttons', () => {
    const out = draw('basics-e1');
    for (const t of ['Description', 'Hints', 'Solution', 'My submissions', 'Testcase', 'Test result']) expect(out).toContain(`>${t}<`);
    expect(out).toContain('Even or odd');
    for (const l of ['Python', 'JavaScript', 'Java', 'C++']) expect(out).toContain(`>${l}<`);
    expect(out).toContain('data-testid="px-run"');
    expect(out).toContain('data-testid="pp-submit"');
    expect(out).toContain('data-testid="pp-debug-btn"');
    expect(out).toContain('Example 1');
  });
  it('shows the follow-up under the constraints for a Medium problem', () => {
    const out = draw('basics-m1');
    expect(out).toContain('Follow-up');
    expect(out).toContain('Can you skip even numbers after 2');
    expect(out.indexOf('Constraints')).toBeLessThan(out.indexOf('Follow-up'));
    expect(draw('basics-e1')).not.toContain('Follow-up');
  });
  it('layouts, split and headlines', () => {
    expect(LAYOUTS.map((l) => l.id)).toEqual(['default', 'side', 'notes', 'debug']);
    expect(DEFAULTS.lang).toBe('python');
    expect(clampSplit(5)).toBe(25);
    expect(clampSplit(99)).toBe(70);
    expect(headline({ status: 'ok', kind: 'submit', cases: [{ ok: true }, { ok: true }] })).toBe('Accepted');
    expect(headline({ status: 'timeout' })).toBe('Time limit exceeded'); // Python and JavaScript both end with this status
    expect(headline({ status: 'error', error: 'SyntaxError: invalid syntax' })).toBe('Error');
    expect(headline({ status: 'ok', kind: 'submit', cases: [{ ok: true }, { ok: false }] })).toBe('Wrong answer');
    expect(headline({ status: 'ok', kind: 'run', cases: [{ ok: true }, { ok: null }] })).toBe('All passed');
    expect(headline({ status: 'soon' })).toBe('Coming soon');
  });
  it('has the shared drag divider between the question and the code', () => {
    const out = draw('basics-e1');
    expect(out).toMatch(/class="pp-divider "[^>]*role="separator"[^>]*aria-orientation="vertical"[^>]*aria-label="Resize the question panel"[^>]*aria-valuenow="42"/);
    expect(out).toContain('data-testid="pp-divider"');
    expect(out).toContain('title="Drag to resize. Double-click to reset."');
  });
  it('fits the window: one-row toolbar (language and More), code over Testcase with a drag handle, status beside Run', () => {
    const out = draw('arrays-m1');
    expect(out).toContain('class="stack g12 pp-page pp-fit"');
    const bar = out.slice(out.indexOf('class="pp-bar"'), out.indexOf('</div>', out.indexOf('data-testid="pp-more"')));
    expect(bar).toContain('data-testid="pp-lang"');
    expect(bar).toContain('data-testid="pp-more"');
    for (const t of ['pp-format', 'pp-reset', 'pp-dark', 'pp-font', 'pp-layouts', 'pp-focus', 'pp-full']) expect(out).not.toContain(`data-testid="${t}"`); // in the More menu
    expect(out).toMatch(/class="pp-stack" style="grid-template-rows:minmax\(0, 66fr\) 10px minmax\(0, 34fr\)"/);
    expect(out).toMatch(/role="separator"[^>]*aria-orientation="horizontal"[^>]*aria-label="Resize the code and Testcase panels"[^>]*aria-valuenow="66"[^>]*data-testid="pp-divider-y"/);
    const actions = out.slice(out.indexOf('data-testid="pp-actions"'));
    expect(actions.indexOf('data-testid="pp-status"')).toBeLessThan(actions.indexOf('data-testid="pp-submit"'));
  });
  it('hints start closed', () => {
    const out = renderToStaticMarkup(<Hints hints={['a', 'b']} />);
    expect(out).toContain('Hint 1');
    expect(out).toContain('aria-expanded="false"');
  });
});

describe('layouts menu', () => {
  it('opens under the button, or above it near the bottom, always inside the window', async () => {
    const { placeMenu } = await import('./Problem');
    const view = { width: 1280, height: 800 };
    expect(placeMenu({ top: 100, bottom: 144, right: 1200 }, { width: 300, height: 320 }, view)).toEqual({ left: 900, top: 150 });
    expect(placeMenu({ top: 600, bottom: 644, right: 1200 }, { width: 300, height: 320 }, view)).toEqual({ left: 900, top: 274 });
    expect(placeMenu({ top: 100, bottom: 144, right: 200 }, { width: 300, height: 320 }, view).left).toBe(8);
    expect(placeMenu({ top: 300, bottom: 344, right: 1200 }, { width: 300, height: 700 }, view).top).toBe(92);
  });
  it('draws a picture for each layout and Focus mode', async () => {
    const { LayoutPicture } = await import('./Problem');
    const side = renderToStaticMarkup(<LayoutPicture id="side" />);
    expect(side.match(/pp-pic-col/g)).toHaveLength(3);
    expect(renderToStaticMarkup(<LayoutPicture id="notes" />)).toContain('pp-pic-N');
    expect(renderToStaticMarkup(<LayoutPicture id="focus" />)).not.toContain('pp-pic-Q');
  });
});

describe('solution tab', () => {
  it('shows a tab per language, how it works, time, space and the common mistake', async () => {
    const { SolutionBody } = await import('./problem/Question');
    const { problemById } = await import('../../../lib/coding');
    const out = renderToStaticMarkup(<SolutionBody p={problemById('basics-e2')} lang="javascript" />);
    expect(out).toContain('>Python<');
    expect(out).toContain('>JavaScript<');
    expect(out).toMatch(/data-testid="pp-sol-javascript"[^>]*aria-selected="true"|aria-selected="true"[^>]*data-testid="pp-sol-javascript"/);
    expect(out).toContain('function digitSum(n)');
    expect(out).toContain('How it works');
    expect(out).toContain('O(d), d = number of digits');
    expect(out).toContain('Common mistake');
  });
});

describe('end of a topic', () => {
  const live = TOPICS.filter((t) => t.live);
  it('the last problem opens the first Easy problem of the next topic, or goes back to all topics', () => {
    TOPICS.forEach((t, i) => {
      if (!t.live) return;
      const last = t.problems[t.problems.length - 1];
      const after = TOPICS[i + 1];
      const out = draw(last.id);
      expect(out).not.toContain('data-testid="px-next"');
      if (after && after.live) {
        const first = after.problems.find((x) => x.level === 'easy');
        expect(nextTopicStart(last.id)).toBe(first);
        expect(out).toMatch(new RegExp(`data-testid="px-next-topic"[^>]*href="/me/practice/coding/${first.id}"`));
        expect(out).toContain('Next topic');
        expect(out).not.toContain('px-all-topics');
      } else {
        expect(nextTopicStart(last.id)).toBe(null);
        expect(out).toContain('data-testid="px-all-topics" href="/me/practice/coding"');
        expect(out).toContain('Back to all topics');
        expect(out).not.toContain('px-next-topic');
      }
    });
  });
  it('basics-h10 leads on to arrays; the last live topic before a Soon one goes back to all topics', () => {
    expect(draw('basics-h10')).toMatch(/data-testid="px-next-topic" aria-label="Next topic: Arrays" href="\/me\/practice\/coding\/arrays-e1"/);
    const end = live.find((t) => !TOPICS[TOPICS.indexOf(t) + 1]?.live);
    expect(draw(end.problems[end.problems.length - 1].id)).toContain('Back to all topics');
  });
  it('a problem in the middle keeps Next and shows neither end button', () => {
    const out = draw('basics-e1');
    expect(out).toContain('data-testid="px-next"');
    expect(out).not.toContain('px-next-topic');
    expect(out).not.toContain('px-all-topics');
    expect(nextTopicStart('basics-e1')).toBe(null);
    expect(nextTopicStart('nope')).toBe(null);
  });
});
