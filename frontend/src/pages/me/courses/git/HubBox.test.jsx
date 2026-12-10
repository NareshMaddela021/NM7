// @vitest-environment happy-dom
// nm7 Courses, Git and GitHub basics: the practice GitHub panel of a lesson scene (HubBox, chapters 6 and 7), drawn
// from the frames the player makes by running each step on the simulated Git, so what it shows is what happened.
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import L52 from '../../../../content/courses/git/lessons/git-5-2.json';
import L62 from '../../../../content/courses/git/lessons/git-6-2.json';
import L72 from '../../../../content/courses/git/lessons/git-7-2.json';
import { compileLesson } from '../../../../lib/lessons/git/play';
import { GIT_STRINGS } from '../../../../lib/lessons/git/strings';
import GitScene from './GitScene';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const t = (k, v = {}) => String(GIT_STRINGS.en[k] ?? k).replace(/\{(\w+)\}/g, (m, x) => (x in v ? v[x] : m));
let host; let root;
beforeEach(() => { host = document.createElement('div'); document.body.append(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); });
const draw = async (lesson, k) => { await act(async () => { root.render(<GitScene frame={compileLesson(lesson).steps[k].end} t={t} />); }); };
const text = (id) => host.querySelector(`[data-testid="${id}"]`)?.textContent || '';

describe('the practice GitHub panel in a lesson scene', () => {
  it('shows an empty repository, then the pushed commits', async () => {
    await draw(L62, 0);
    expect(text('gx-hubbox')).toContain('asha/portfolio');
    expect(text('gx-hubbox')).toContain('nothing sent here yet');
    await draw(L62, 2);
    expect(text('gx-hubbox-branch-main')).toBe('main3 commits');
  });
  it('follows a pull request through its review to the merge', async () => {
    await draw(L72, 0);
    expect(text('gx-hubbox-pr-1')).toContain('Add contact section');
    expect(text('gx-hubbox-pr-1')).toContain('Open, changes requested');
    await draw(L72, L72.steps.length - 1);
    expect(text('gx-hubbox-pr-1')).toContain('Merged, approved');
    expect(text('gx-site')).toContain('Email');
  });
  it('is not drawn in a lesson without the practice GitHub', async () => {
    await draw(L52, 1);
    expect(host.querySelector('[data-testid="gx-hubbox"]')).toBe(null);
    expect(host.querySelector('[data-testid="gx-scene"]')).not.toBe(null);
  });
});
