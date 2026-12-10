// @vitest-environment happy-dom
// nm7 Courses, Git and GitHub basics: the practice terminal with the practice GitHub. A task connects a repository,
// pushes a branch, opens a pull request on the Practice GitHub tab, gets a teammate's scripted review, merges it and
// the goals tick. Also: up brings back the last command, the file editor saves a file, Reset starts again. Nothing
// here touches a real Git or GitHub.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { ct } from '../../../../lib/lessons/strings';
import { hubUrl } from '../../../../lib/lessons/git/hub';
import GitTerminal from './GitTerminal';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const t = ct('en');
let host; let root;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
const click = async (id) => { await act(async () => { q(id).click(); }); };
const setValue = async (el, v) => {
  const proto = el.tagName === 'TEXTAREA' ? window.HTMLTextAreaElement.prototype : el.tagName === 'SELECT' ? window.HTMLSelectElement.prototype : window.HTMLInputElement.prototype;
  await act(async () => {
    Object.getOwnPropertyDescriptor(proto, 'value').set.call(el, v);
    el.dispatchEvent(new Event(el.tagName === 'SELECT' ? 'change' : 'input', { bubbles: true }));
  });
};
const type = async (line) => { await setValue(q('gx-input'), line); await act(async () => { q('gx-input').form.requestSubmit(); }); };

const TASK = {
  text: 'Share the about page through a pull request.',
  start: {
    files: { 'index.html': '<h1>Asha</h1>' },
    run: ['git init', 'git add .', 'git commit -m "Home page"', `git remote add origin ${hubUrl('you', 'portfolio')}`, 'git push -u origin main'],
    hub: { user: 'you', repos: [{ name: 'portfolio', site: true, script: [{ on: 'pr-open', review: { by: 'Ravi', state: 'approve', text: 'Nice' } }] }] },
    site: true,
  },
  goals: [{ text: 'Push the about branch', check: { hubBranch: 'about' } }, { text: 'Merge it with a pull request', check: { pr: { state: 'merged' } } }],
  hints: [{ when: { code: 'no-upstream' }, text: 'Use git push -u origin about' }],
  hint: 'Push, then open a pull request.',
};

beforeEach(() => {
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('the practice terminal and practice GitHub', () => {
  it('push, open a pull request, read the review, merge: goals tick and onSolved is called once', async () => {
    const onSolved = vi.fn();
    await act(async () => { root.render(<GitTerminal task={TASK} t={t} onSolved={onSolved} />); });
    await type('git switch -c about');
    await type('echo "<p>About me</p>" > about.html');
    await type('git add .');
    await type('git commit -m "Add about page"');
    await type('git push');
    expect(q('gx-term-screen').textContent).toContain('has no upstream branch');
    await click('gx-hint');
    expect(q('gx-hint-text').textContent).toBe('Use git push -u origin about');
    await type('git push -u origin about');
    expect(q('gx-goal-0').getAttribute('data-done')).toBe('true');
    await click('gx-tab-hub');
    expect(q('gx-hub-url').textContent).toBe(hubUrl('you', 'portfolio'));
    expect(q('gx-hub-site').textContent).toContain('Asha');
    await click('gx-hub-compare-about');
    await setValue(q('gx-pr-title'), 'About page');
    await act(async () => { q('gx-pr-form').requestSubmit(); });
    expect(q('gx-pr-talk').textContent).toContain('Ravi');
    expect(q('gx-pr-mergeable').textContent).toContain('Approved');
    await click('gx-pr-merge');
    expect(q('gx-pr-state').textContent).toBe('Merged');
    expect(q('gx-solved')).not.toBeNull();
    expect(onSolved).toHaveBeenCalledTimes(1);
    await click('gx-pr-delete-branch');
    await click('gx-hub-code');
    expect(q('gx-hub-history').textContent).toContain('Merge pull request #1');
  });

  it('brings back the last command, edits a file and resets', async () => {
    await act(async () => { root.render(<GitTerminal task={TASK} t={t} />); });
    await type('git status');
    await act(async () => { q('gx-input').dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowUp', bubbles: true })); });
    expect(q('gx-input').value).toBe('git status');
    await click('gx-edit-index.html');
    await setValue(q('gx-edit-text'), '<h1>Asha Reddy</h1>');
    await click('gx-edit-save');
    expect(q('gx-state-index.html').textContent).toBe('modified');
    expect(q('gx-file-body').textContent).toContain('Asha Reddy');
    await click('gx-reset');
    expect(q('gx-state-index.html').textContent).toBe('committed');
  });
});
