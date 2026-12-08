// @vitest-environment happy-dom
// Hands-on task proof on a roadmap step: status chip, the proof input the task asks for, "Mark as done" locked until
// there is proof, Undo done, "Show on my Job Profile" only after done, "Add proof" on old ticks, and N of M done.
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import StepPractice from './StepQuiz';
import { localTask } from '../../../lib/roadmapStore';
import { quizFor } from '../../../lib/stepQuiz';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const step = { id: 's1', n: 1, title: 'Step one' };
const tasks = quizFor('data-analyst', 's1').tasks;
let host; let root; let prog; let calls;
const q = (sel) => host.querySelector(`[data-testid="${sel}"]`);
const text = (sel) => q(sel)?.textContent;

async function draw() {
  const taskAction = async (tid, a) => {
    calls.push([tid, a.kind]);
    prog = { ...prog, tasks: { ...prog.tasks, [tid]: localTask(prog.tasks[tid], a) } };
    await draw();
  };
  await act(async () => { root.render(<StepPractice slug="data-analyst" step={step} prog={prog} recordQuiz={async () => null} taskAction={taskAction} />); });
}
async function type(el, value) {
  const set = Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el), 'value').set;
  await act(async () => { set.call(el, value); el.dispatchEvent(new Event('input', { bubbles: true })); });
}
async function click(el) { await act(async () => { el.click(); }); }

describe('hands-on task proof on a step', () => {
  beforeEach(() => { calls = []; prog = { tasks: {} }; host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
  afterEach(() => { act(() => root.unmount()); host.remove(); });

  it('the content asks for these proofs', () => {
    expect(tasks.map((t) => t.proof)).toEqual(['link', 'link']);
  });

  it('locks Mark as done until proof is saved, then Done, Show on my Job Profile and Undo done', async () => {
    await draw();
    const id = 's1-task-1';
    expect(text(`${id}-status`)).toBe('Not started');
    expect(text('lp-tasks-count-s1')).toBe('0 of 2 done');
    expect(q(`${id}-done`).disabled).toBe(true);
    expect(q(`${id}-show`)).toBe(null);
    await type(q(`${id}-input`), 'http://not-https.example.com');
    await click(q(`${id}-save`));
    expect(host.textContent).toContain('Add a full https link');
    expect(calls).toEqual([]);
    await type(q(`${id}-input`), 'https://docs.example.com/my-sheet');
    await click(q(`${id}-save`));
    expect(calls).toEqual([[id, 'proof']]);
    expect(text(`${id}-status`)).toBe('Proof added');
    expect(q(`${id}-done`).disabled).toBe(false);
    await click(q(`${id}-done`));
    expect(text(`${id}-status`)).toBe('Done');
    expect(text('lp-tasks-count-s1')).toBe('1 of 2 done');
    expect(q(`${id}-show`).checked).toBe(false); // off by default
    await click(q(`${id}-show`));
    expect(prog.tasks[id].show).toBe(true);
    await click(q(`${id}-undo`));
    expect(text(`${id}-status`)).toBe('Proof added');
    expect(prog.tasks[id].show).toBe(false);
    expect(q(`${id}-replace`)).not.toBe(null);
  });

  it('old ticks without proof stay done and show Add proof', async () => {
    prog = { tasks: { 's1-task-2': { done: true, github: '' } } };
    await draw();
    expect(text('s1-task-2-status')).toBe('Done');
    expect(q('s1-task-2-remind').textContent).toMatch(/Add proof/);
    expect(q('s1-task-2-show')).toBe(null);
    expect(text('lp-tasks-count-s1')).toBe('1 of 2 done');
  });
});
