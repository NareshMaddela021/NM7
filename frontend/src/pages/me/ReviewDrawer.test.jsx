// @vitest-environment happy-dom
// The review drawer: every answer for one application with "X of Y ready", only the missing questions (choices as
// buttons), consent / personal questions left for the candidate with no input, answers saved to the saved answers,
// Esc closes and focus stays inside; strings in English, Telugu and Hindi.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const calls = [];
const D = {
  id: 'k1', state: 'ready', job: { title: 'Data Analyst', company: 'Zeta' }, closed: false,
  items: [
    { key: 'a:0', label: 'Why this role?', value: 'I build SQL dashboards.', source: 'kit' },
    { key: 'p:email', label: 'Email', value: 'sai@example.com', source: 'profile' },
    { key: 'cover', label: 'Cover note', value: 'Hello', source: 'cover' },
  ],
  missing: [
    { id: 'q2', text: 'Which shift suits you?', kind: 'choice', options: ['Day', 'Night'], source: 'job' },
    { id: 'q4', text: 'Years of SQL', kind: 'number', options: [], source: 'form' },
    { id: 'h1', text: 'Preferred location', kind: 'text', options: [], source: 'helper', choice: true },
  ],
  left: [{ text: 'I agree to the terms and conditions', why: 'consent' }, { text: 'Gender', why: 'personal' }],
  ready: 3, total: 6, helperFill: { filled: 10, total: 14 },
};
vi.mock('../../services/http', async (real) => ({
  ...(await real()),
  http: vi.fn(async (url, opts = {}) => {
    calls.push({ url, ...opts });
    if (opts.method === 'POST') return { ...D, missing: D.missing.slice(2), ready: 5, saved: 2 };
    return D;
  }),
}));

const { default: ReviewDrawer, ReviewButton, bodyOf, labelOf } = await import('./ReviewDrawer');
const { RV_STRINGS, rt } = await import('./reviewStrings');

let host; let root;
const q = (sel) => document.querySelector(sel);
const qa = (sel) => [...document.querySelectorAll(sel)];
const flush = () => act(async () => { await Promise.resolve(); });

describe('review drawer helpers', () => {
  it('sends only answered questions, numbers as numbers', () => {
    expect(bodyOf(D.missing, { q2: 'Day', q4: ' 3 ', h1: '  ' })).toEqual({ q2: 'Day', q4: 3 });
  });
  it('labels profile fields in the reader’s language and keeps the company’s words', () => {
    expect(labelOf(D.items[1], rt('hi'))).toBe('ईमेल');
    expect(labelOf(D.items[2], rt('te'))).toBe('కవర్ నోట్');
    expect(labelOf(D.items[0], rt('hi'))).toBe('Why this role?');
    expect(rt('en')('rv.progress', { x: 3, y: 6 })).toBe('3 of 6 ready');
    expect(rt('en')('rv.missingH', { n: 1 })).toBe('1 question for you');
  });
  it('has every English string in Telugu and Hindi', () => {
    for (const l of ['te', 'hi']) expect(Object.keys(RV_STRINGS[l]).sort()).toEqual(Object.keys(RV_STRINGS.en).sort());
  });
});

describe('review drawer', () => {
  beforeEach(() => { calls.length = 0; host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
  afterEach(() => { act(() => root.unmount()); host.remove(); });

  it('lists the answers, the progress and only the missing questions; consent is left with no input', async () => {
    await act(async () => { root.render(<ReviewDrawer id="k1" onClose={vi.fn()} toast={vi.fn()} />); });
    await flush();
    expect(calls[0].url).toBe('/api/me/auto-apply/v2/review/k1');
    expect(q('[role="dialog"]').getAttribute('aria-modal')).toBe('true');
    expect(q('[data-testid="rv-progress"]').textContent).toBe('3 of 6 ready');
    expect(q('[data-testid="rv-helper-fill"]').textContent).toContain('10 of 14');
    expect(qa('[data-testid="rv-item"]').length).toBe(3);
    expect(qa('[data-testid="rv-question"]').length).toBe(3);
    expect(qa('[data-testid="rv-choice"]').map((b) => b.textContent)).toEqual(['Day', 'Night']);
    const left = q('[data-testid="rv-left"]');
    expect(left.textContent).toContain('I agree to the terms and conditions');
    expect(left.querySelectorAll('input, button, textarea, select').length).toBe(0); // never ticked here
    expect(q('[data-testid="rv-missing"]').textContent).toContain('The helper couldn’t fill 1 field');
  });

  it('saves the answers given and shows what is left', async () => {
    const toast = vi.fn(); const onSaved = vi.fn();
    await act(async () => { root.render(<ReviewDrawer id="k1" onClose={vi.fn()} toast={toast} onSaved={onSaved} />); });
    await flush();
    await act(async () => { q('[data-testid="rv-save"]').click(); });
    expect(q('[data-testid="rv-error"]').textContent).toBe('Answer at least one question first.');
    const day = qa('[data-testid="rv-choice"]')[0];
    await act(async () => { day.click(); });
    expect(day.getAttribute('aria-pressed')).toBe('true');
    const num = q('input[type="number"]');
    await act(async () => {
      Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(num, '2');
      num.dispatchEvent(new Event('input', { bubbles: true }));
    });
    await act(async () => { q('[data-testid="rv-save"]').click(); });
    await flush();
    const post = calls.find((c) => c.method === 'POST');
    expect(post.url).toBe('/api/me/auto-apply/v2/review/k1/answers');
    expect(post.body).toEqual({ answers: { q2: 'Day', q4: 2 } });
    expect(toast).toHaveBeenCalledWith('Saved. Nm7 fills these in next time.');
    expect(onSaved).toHaveBeenCalled();
    expect(q('[data-testid="rv-progress"]').textContent).toBe('5 of 6 ready');
  });

  it('opens from its button, keeps focus inside, Esc closes and focus goes back', async () => {
    await act(async () => { root.render(<ReviewButton id="k1" toast={vi.fn()} missing={2} />); });
    const btn = q('[data-testid="rv-open"]');
    expect(btn.textContent).toBe('Review answers (2 to answer)');
    btn.focus();
    await act(async () => { btn.click(); });
    await flush();
    const dialog = q('[role="dialog"]');
    expect(dialog).not.toBeNull();
    expect(dialog.contains(document.activeElement)).toBe(true);
    await act(async () => { document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true })); });
    expect(q('[role="dialog"]')).toBeNull();
    expect(document.activeElement).toBe(q('[data-testid="rv-open"]'));
  });
});
