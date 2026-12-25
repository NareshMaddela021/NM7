// @vitest-environment happy-dom
// The Prompt engineering course's prompt challenge: Run scores the prompt in the browser (the exact token count, the
// checklist, the score out of 100) and the Test result tab shows each item met or missed; 90 passes.
import { afterEach, describe, expect, it } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import FILE from '../../../../../content/pecourse/lessons/pe-2-1.json';
import { PromptResult, scoreNow, wordCount, wordingOf } from './PeWorkspace';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const Q = FILE.questions[0];
let host = null;
let root = null;
afterEach(() => { act(() => root?.unmount()); host?.remove(); host = null; root = null; });
const draw = (node) => { host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); act(() => root.render(node)); return host; };

describe('a prompt challenge', () => {
  it('the model prompt passes with its exact token count', async () => {
    const r = await scoreNow(Q, Q.reference);
    expect(r.tokens).toBe(Q.refTokens);
    expect(r.score).toBeGreaterThanOrEqual(90);
  });

  it('a prompt with only a Task misses the other items and shows each one with its hint', async () => {
    const r = await scoreNow(Q, 'Write a canteen notice.');
    expect(r.score).toBeLessThan(90);
    const el = draw(<PromptResult res={{ status: 'ok', ...r }} q={Q} />);
    expect(el.querySelector('[data-testid="pe-score"]').textContent).toContain('Not yet');
    expect(el.querySelector('[data-testid="pe-check-task"]').textContent).toMatch(/^Met/);
    expect(el.querySelector('[data-testid="pe-check-role"]').textContent).toContain(Q.mustHaves[0].hint);
    expect(el.querySelector('[data-testid="pe-tokens"]').textContent).toContain(`the model prompt is ${Q.refTokens}`);
  });

  it('an empty box asks for a prompt first', () => {
    const el = draw(<PromptResult res={{ status: 'empty' }} q={Q} />);
    expect(el.querySelector('[data-testid="pe-res-blank"]')).toBeTruthy();
  });
});

describe('a written task (the AI product management course: "answerKind": "written")', () => {
  const W = { ...Q, answerKind: 'written' };
  it('reads "your answer" and "the model answer" in place of the prompt', async () => {
    expect(wordingOf(W).Noun).toBe('Answer');
    expect(wordingOf(Q).Noun).toBe('Prompt');
    const r = await scoreNow(W, 'Write a canteen notice.');
    const el = draw(<PromptResult res={{ status: 'ok', ...r }} q={W} />);
    expect(el.querySelector('[data-testid="pe-tokens"]').textContent).toContain(`your answer is ${r.tokens} tokens; the model answer is ${W.refTokens}`);
    expect(el.textContent).not.toMatch(/prompt/i);
  });
  it('an empty box asks for an answer, and the footer counts words', () => {
    const el = draw(<PromptResult res={{ status: 'empty' }} q={W} />);
    expect(el.querySelector('[data-testid="pe-res-blank"]').textContent).toBe('Write your answer first. The box is empty.');
    expect(wordCount('  Users  wait 2 days\nfor a reply. ')).toBe(7);
    expect(wordCount('')).toBe(0);
  });
});

describe('a DAX measure (the Power BI course: "answerKind": "dax")', () => {
  const D = { ...Q, answerKind: 'dax' };
  it('reads "your measure" and "the model measure" in place of the prompt', async () => {
    expect(wordingOf(D).Noun).toBe('DAX');
    expect(wordingOf(D).file).toBe('measure.dax');
    const r = await scoreNow(D, 'Hyderabad Sales = CALCULATE([Total Sales], Stores[City] = "Hyderabad")');
    const el = draw(<PromptResult res={{ status: 'ok', ...r }} q={D} />);
    expect(el.querySelector('[data-testid="pe-tokens"]').textContent).toContain(`your measure is ${r.tokens} tokens; the model measure is ${D.refTokens}`);
    expect(el.textContent).not.toMatch(/prompt/i);
  });
  it('an empty box asks for a measure', () => {
    const el = draw(<PromptResult res={{ status: 'empty' }} q={D} />);
    expect(el.querySelector('[data-testid="pe-res-blank"]').textContent).toBe('Write your measure first. The box is empty.');
  });
});
