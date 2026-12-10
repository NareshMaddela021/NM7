// @vitest-environment happy-dom
// nm7 Practice: Prompt practice (Courses I2). The list (x of 60 solved, chips per kind, Solved marks, the AI course
// link and the prompting lessons) and a task: the situation, the prompt, the options and Check. The server marks the
// answer (mocked here, with made-up replies): wrong shows the hint and Try again, right shows why, the points and Next.
// Waits on page state, never on fixed sleeps. Fake data only.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const answers = { 'prompt-better-1': { solved: true, tries: 1 } };
const answerTask = vi.fn();
vi.mock('../../../lib/prompts', async (orig) => {
  const real = await orig();
  return { ...real, answerTask: (...a) => answerTask(...a), usePrompts: () => ({ loading: false, answers, solved: Object.values(answers).filter((x) => x.solved).length, error: '', mark: vi.fn() }) };
});
vi.mock('../MeLayout', () => ({ MeHead: ({ title, sub }) => <header><h1>{title}</h1><p>{sub}</p></header> }));

const { default: PromptPractice } = await import('./PromptPractice');
const { taskById } = await import('../../../lib/prompts');

let host; let root;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
const click = async (id) => { await act(async () => { q(id).click(); }); };
const ready = async (sel) => {
  for (let i = 0; i < 2000 && !host.querySelector(sel); i += 1) {
    await act(async () => { await new Promise((r) => setTimeout(r, 5)); });
  }
};
const render = async (path) => {
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/me/practice/prompts" element={<PromptPractice />} />
          <Route path="/me/practice/prompts/:id" element={<PromptPractice />} />
        </Routes>
      </MemoryRouter>,
    );
  });
};

beforeEach(() => { host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); answerTask.mockReset(); });
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('Prompt practice list', () => {
  it('shows my progress, all 60 tasks with Solved marks, and filters by kind with the prompting lessons', async () => {
    await render('/me/practice/prompts');
    await ready('[data-testid="pp-progress"]');
    expect(q('pp-progress').textContent).toBe('1/60 solved');
    expect(host.querySelectorAll('[data-testid^="pp-task-"]')).toHaveLength(60);
    expect(q('pp-task-prompt-better-1').textContent).toContain('Solved');
    expect(q('pp-task-prompt-better-2').textContent).not.toContain('Solved');
    expect(q('pp-course').getAttribute('href')).toBe('/me/courses/ai');
    expect(q('pp-lessons')).toBeNull();
    await click('pp-chip-fix');
    expect(host.querySelectorAll('[data-testid^="pp-task-"]')).toHaveLength(20);
    expect(q('pp-task-prompt-fix-1').getAttribute('href')).toBe('/me/practice/prompts/prompt-fix-1');
    expect(q('pp-lesson-ai-3-5').getAttribute('href')).toBe('/me/courses/ai/ai-3-5');
  });
});

describe('a Prompt practice task', () => {
  it('a wrong answer shows the hint and Try again; a right one shows why, the points and Next', async () => {
    const task = taskById('prompt-missing-3');
    await render('/me/practice/prompts/prompt-missing-3');
    await ready('[data-testid="pp-question"]');
    expect(q('pp-situation').textContent).toBe(task.situation);
    expect(q('pp-prompt').textContent).toBe(task.prompt);
    expect(q('pp-check').disabled).toBe(true);
    answerTask.mockResolvedValueOnce({ right: false, first: false, points: 0, solved: false, tries: 1, hint: 'A made-up hint for the test.' });
    await click('pp-opt-0');
    await click('pp-check');
    await ready('[data-testid="pp-hint"]');
    expect(answerTask).toHaveBeenCalledWith('prompt-missing-3', 0);
    expect(q('pp-verdict').textContent).toContain('Not this one');
    expect(q('pp-hint').textContent).toBe('Hint: A made-up hint for the test.');
    expect(q('pp-opt-0').dataset.state).toBe('wrong');
    await click('pp-again');
    expect(q('pp-hint')).toBeNull();
    answerTask.mockResolvedValueOnce({ right: true, first: true, points: 2, solved: true, tries: 2, answer: 1, why: 'A made-up reason for the test.' });
    await click('pp-opt-1');
    await click('pp-check');
    await ready('[data-testid="pp-why"]');
    expect(q('pp-verdict').textContent).toContain('Right.');
    expect(q('pp-verdict').textContent).toContain('+2 points');
    expect(q('pp-why').textContent).toBe('A made-up reason for the test.');
    expect(q('pp-opt-1').dataset.state).toBe('right');
    expect(q('pp-next').getAttribute('href')).toBe('/me/practice/prompts/prompt-missing-4');
    expect(q('pp-again')).toBeNull();
    expect(q('pp-lesson-ai-3-4')).toBeTruthy();
  });

  it('says so when the answer cannot be checked (the preview has no server)', async () => {
    answerTask.mockRejectedValueOnce(new Error('Prompt practice is marked on the nm7 server. Sign in on nm7 to check your answer.'));
    await render('/me/practice/prompts/prompt-better-2');
    await ready('[data-testid="pp-question"]');
    expect(q('pp-prompt')).toBeNull(); // choose the better prompt: the options are the prompts
    await click('pp-opt-1');
    await click('pp-check');
    await ready('[data-testid="pp-error"]');
    expect(q('pp-error').textContent).toContain('marked on the nm7 server');
  });

  it('says when a task is not here', async () => {
    await render('/me/practice/prompts/prompt-better-99');
    expect(host.textContent).toContain('This task isn\'t here.');
  });
});
