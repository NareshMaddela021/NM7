// @vitest-environment happy-dom
// Hands-on task proof on a roadmap step: status chip, the proof input the task asks for, "Mark as done" locked until
// there is proof, Undo done, "Show on my Job Profile" only after done, "Add proof" on old ticks, N of M done, using
// another kind of proof than the suggested one, and the kind shown on the Job Profile. Every link here is made up.
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import StepPractice from './StepQuiz';
import LearnProjects from '../../../components/LearnProjects';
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
async function choose(el, value) {
  const set = Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el), 'value').set;
  await act(async () => { set.call(el, value); el.dispatchEvent(new Event('change', { bubbles: true })); });
}
const W40 = Array(40).fill('insight').join(' ');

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

  it('the suggested kind is chosen at first, with a labelled control to use another kind', async () => {
    await draw();
    const id = 's1-task-1';
    const sel = q(`${id}-kind-select`);
    expect(sel.value).toBe('link');
    expect(host.querySelector(`label[for="${id}-kind-select"]`).textContent).toBe('Use another kind of proof');
    expect([...sel.options].map((o) => o.textContent)).toEqual(['GitHub link', 'File', 'Link (suggested)', 'Written answer']);
    expect(text(`${id}-suggested`)).toBe('Suggested proof: Link');
  });

  it('switching the kind switches the check, and the chosen kind is saved with the proof', async () => {
    await draw();
    const id = 's1-task-1';
    await choose(q(`${id}-kind-select`), 'text');
    expect(q(`${id}-input`).tagName).toBe('TEXTAREA');
    await type(q(`${id}-input`), 'https://docs.example.com/my-sheet'); // a good link, but not a written answer
    await click(q(`${id}-save`));
    expect(host.textContent).toContain('Write at least 40 words');
    expect(calls).toEqual([]);
    await type(q(`${id}-input`), W40);
    await click(q(`${id}-save`));
    expect(calls).toEqual([[id, 'proof']]);
    expect(prog.tasks[id].proof).toEqual({ type: 'text', text: W40 });
    expect(text(`${id}-kind`)).toBe('Your proof: Written answer');
    await click(q(`${id}-done`));
    // replace it with another kind: the task stays done
    await click(q(`${id}-replace`));
    expect(q(`${id}-kind-select`).value).toBe('text');
    await choose(q(`${id}-kind-select`), 'github');
    await type(q(`${id}-input`), 'https://docs.example.com/my-sheet');
    await click(q(`${id}-save`));
    expect(host.textContent).toContain('Add a GitHub repo link');
    await type(q(`${id}-input`), 'https://github.com/asha-test/sales-tracker');
    await click(q(`${id}-save`));
    expect(prog.tasks[id].proof).toEqual({ type: 'github', url: 'https://github.com/asha-test/sales-tracker' });
    expect(text(`${id}-status`)).toBe('Done');
    expect(text(`${id}-kind`)).toBe('Your proof: GitHub link');
    await click(q(`${id}-replace`));
    await choose(q(`${id}-kind-select`), 'file');
    expect(q(`${id}-input`).type).toBe('file');
    expect(q(`${id}-save`).disabled).toBe(true); // no file chosen yet
  });

  it('an old proof saved without a kind falls back to the suggested kind', async () => {
    prog = { tasks: { 's1-task-1': { done: true, proof: { url: 'https://docs.example.com/old' } }, 's1-task-2': { proof: { text: W40 } } } };
    await draw();
    expect(text('s1-task-1-status')).toBe('Done');
    expect(text('s1-task-1-kind')).toBe('Your proof: Link');
    expect(q('s1-task-1-remind')).toBe(null);
    expect(q('s1-task-1-show')).not.toBe(null);
    expect(text('s1-task-2-kind')).toBe('Your proof: Written answer');
    expect(text('lp-tasks-count-s1')).toBe('1 of 2 done');
  });

  it('the Job Profile listing shows the kind of each proof, also for an old proof without one', async () => {
    const items = [
      { slug: 'data-analyst', taskId: 's1-task-1', proof: { type: 'text', text: W40 } },
      { slug: 'data-analyst', taskId: 's1-task-2', proof: { url: 'https://docs.example.com/old' } },
    ];
    await act(async () => { root.render(<LearnProjects items={items} filePath={() => ''} />); });
    for (let i = 0; i < 100 && !q('learn-projects'); i += 1) await act(async () => { await new Promise((r) => setTimeout(r, 50)); });
    const kinds = [...host.querySelectorAll('[data-testid="learn-project-kind"]')].map((el) => el.textContent);
    expect(kinds).toEqual(['Written answer', 'Link']);
  });
});
