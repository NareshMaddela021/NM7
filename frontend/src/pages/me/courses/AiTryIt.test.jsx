// @vitest-environment happy-dom
// nm7 Courses, AI basics for everyone, Try it: the four games on pre-written data. Think like an LLM (the reference
// lesson's rounds: after each pick the chances with the top one highlighted and my pick outlined, and a short why;
// 2 of 3 passes, 1 of 3 asks to try again), find the made-up fact, the prompt workbench (a weak change says why, a good
// one shows the better ask and answer) and safe-or-not-safe card sorting. Fake data only.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { ct } from '../../../lib/lessons/strings';
import AiTryIt from './AiTryIt';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const { default: REF } = await import('../../../content/courses/ai/lessons/ai-2-1.json');
const t = ct('en');
let host; let root;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
const click = async (id) => { await act(async () => { q(id).click(); }); };
const show = (tryIt, onSolved) => act(() => { root.render(<AiTryIt lesson={{ tryIt }} t={t} onSolved={onSolved} solved={false} />); });

beforeEach(() => { host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('Think like an LLM', () => {
  it('shows the chances and why after a pick; 2 of 3 right passes', async () => {
    const onSolved = vi.fn();
    show(REF.tryIt, onSolved);
    expect(q('ai-round').textContent).toBe('Round 1 of 3');
    expect(q('ai-bars')).toBeNull();
    await click('ai-opt-below');
    expect(q('ai-bar-attached').dataset.top).toBe('true');
    expect(q('ai-bar-below').dataset.picked).toBe('true');
    expect(q('ai-bar-below').textContent).toContain('your pick');
    expect(q('ai-why').textContent).toContain('attached');
    await click('ai-next-round');
    await click('ai-opt-query');
    await click('ai-next-round');
    await click('ai-opt-four');
    expect(q('ai-why').textContent).toContain('pattern, not maths');
    await click('ai-next-round');
    expect(q('ai-try-right').textContent).toContain('Passed: 2 of 3 right.');
    expect(onSolved).toHaveBeenCalledWith(0);
  });
  it('1 of 3 right asks to try again, and counts the try', async () => {
    const onSolved = vi.fn();
    show(REF.tryIt, onSolved);
    for (const w of ['below', 'store', 'four']) { await click(`ai-opt-${w}`); await click('ai-next-round'); }
    expect(q('ai-try-wrong').textContent).toContain('1 of 3 right. You need 2.');
    expect(onSolved).not.toHaveBeenCalled();
    await click('ai-again');
    for (const w of ['attached', 'query', 'four']) { await click(`ai-opt-${w}`); await click('ai-next-round'); }
    expect(onSolved).toHaveBeenCalledWith(1);
  });
});

describe('Find the made-up fact', () => {
  const tr = { type: 'findFact', task: 'Tap the made-up part of this fake answer.', ask: 'Tell me about Fakeville.',
    sentences: [{ text: 'Fakeville is a small town.' }, { text: 'It won 9 Olympic medals in 1890.', made: true }, { text: 'It has one school.' }],
    why: 'There were no Olympic Games in 1890.' };
  it('a true part says look again; the made-up one is found', async () => {
    const onSolved = vi.fn();
    show(tr, onSolved);
    await click('ai-sentence-0');
    expect(q('ai-try-wrong').textContent).toContain('That part is true');
    expect(q('ai-sentence-0').dataset.state).toBe('true');
    await click('ai-sentence-1');
    expect(q('ai-sentence-1').dataset.state).toBe('made');
    expect(q('ai-try-right').textContent).toContain('no Olympic Games in 1890');
    expect(onSolved).toHaveBeenCalledWith(1);
  });
});

describe('The prompt workbench', () => {
  const tr = { type: 'workbench', task: 'Make this fake ask better, one change at a time.',
    start: { prompt: 'Write about dogs.', answer: 'Dogs are animals.' },
    steps: [
      { options: [{ text: 'Add please', why: 'Manners do not tell it what you want.' }, { text: 'Say who it is for', good: true, why: 'Now it knows the reader.', prompt: 'Write about dogs for a child.', answer: 'Dogs are furry friends.' }] },
      { options: [{ text: 'Ask for 3 short lines', good: true, why: 'A clear shape.', prompt: 'Write 3 short lines about dogs for a child.', answer: 'Dogs wag.\nDogs play.\nDogs love you.' }, { text: 'Use capital letters', why: 'Shouting changes nothing.' }] },
    ] };
  it('a weak change says why; good changes show better pre-written answers until done', async () => {
    const onSolved = vi.fn();
    show(tr, onSolved);
    expect(q('ai-bench-prompt').textContent).toContain('Write about dogs.');
    await click('ai-change-0');
    expect(q('ai-bench-weak').textContent).toContain('Manners');
    expect(q('ai-change-0').disabled).toBe(true);
    await click('ai-change-1');
    expect(q('ai-bench-answer').textContent).toContain('furry friends');
    expect(q('ai-bench-step').textContent).toBe('Change 2 of 2');
    await click('ai-change-0');
    expect(q('ai-bench-done').textContent).toContain('All 2 changes made');
    expect(q('ai-bench-prompt').textContent).toContain('3 short lines');
    expect(onSolved).toHaveBeenCalledWith(1);
  });
});

describe('Safe or not safe to paste', () => {
  const tr = { type: 'sort', task: 'Sort these fake snippets.', bins: ['Safe to paste', 'Not safe'],
    cards: [{ text: 'A public recipe', bin: 0, why: 'Anyone can read it.' }, { text: 'Asha K, phone 90000 00000', bin: 1, why: 'A real person\'s phone number.' }] };
  it('Check waits for every card; a wrong card shows why; all right passes', async () => {
    const onSolved = vi.fn();
    show(tr, onSolved);
    expect(q('ai-sort-check').disabled).toBe(true);
    expect(q('ai-sort-left').textContent).toBe('2 cards left to sort');
    await click('ai-card-0-bin-0');
    await click('ai-card-1-bin-0');
    await click('ai-sort-check');
    expect(q('ai-card-1').dataset.state).toBe('wrong');
    expect(q('ai-card-1').textContent).toContain('phone number');
    expect(q('ai-try-wrong').textContent).toContain('1 in the wrong group');
    await click('ai-card-1-bin-1');
    await click('ai-sort-check');
    expect(q('ai-try-right').textContent).toContain('All sorted right.');
    expect(onSolved).toHaveBeenCalledWith(1);
  });
});
