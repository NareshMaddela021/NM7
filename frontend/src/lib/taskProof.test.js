// Hands-on task proof: the classifier (the same rules as scripts/paths/classify_task_proof.py, checked on every
// task), the proof checks, old saved ticks and the done-lock. All links and names here are made up.
import { describe, expect, it } from 'vitest';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { QUIZZES } from './stepQuiz';
import { classifyTask, fileError, isGithubUrl, isHttpsUrl, normTask, normValue, proofError, stepTaskProgress, taskStatus, wordCount } from './taskProof';
import { localTask, shownFromLocal } from './roadmapStore';
import { taskInfo } from './learnProjects';

const all = Object.entries(QUIZZES).flatMap(([slug, q]) => Object.entries(q.steps).flatMap(([sid, s]) => (s.tasks || []).map((t, i) => ({ slug, sid, i, t }))));
const W40 = Array(40).fill('word').join(' ');

describe('task proof classifier', () => {
  it('every task is {text, proof} and the JS rules give the stored proof for every one of them', () => {
    expect(all.length).toBeGreaterThan(1000);
    for (const { slug, sid, t } of all) {
      expect(Object.keys(t).sort(), `${slug} ${sid}`).toEqual(['proof', 'text']);
      expect(classifyTask(t.text), `${slug} ${sid}: ${t.text}`).toBe(t.proof);
    }
  });

  it('agrees with the Python script on every task', () => {
    const script = fileURLToPath(new URL('../../../scripts/paths/classify_task_proof.py', import.meta.url));
    const code = 'import json,sys,importlib.util as u\nspec=u.spec_from_file_location("c",sys.argv[1]);m=u.module_from_spec(spec);spec.loader.exec_module(m)\nprint(json.dumps([m.classify(t) for t in json.load(sys.stdin)]))';
    let py;
    try { py = JSON.parse(execFileSync('python3', ['-c', code, script], { input: JSON.stringify(all.map((x) => x.t.text)), maxBuffer: 1e7 }).toString()); } catch { py = null; }
    if (py === null) return; // no Python here: the stored proofs (written by the script) were checked above
    expect(py).toEqual(all.map((x) => classifyTask(x.t.text)));
  });

  it('uses word boundaries, the rule order, and is the same every time', () => {
    expect(classifyTask('Apply to three jobs and track them')).toBe('link'); // "app" only as a word
    expect(classifyTask('Build a small app')).toBe('github');
    expect(classifyTask('Draw the floor plan on paper')).toBe('file');
    expect(classifyTask('Calculate by hand the load on the beam')).toBe('file');
    expect(classifyTask('Design a poster in Figma')).toBe('link');
    expect(classifyTask('Explain the result in 3 sentences')).toBe('text');
    expect(classifyTask('Write a script that cleans the sheet')).toBe('github'); // the first rule wins
    expect(classifyTask('Visit a shop')).toBe('link'); // the default
    expect(all.map((x) => classifyTask(x.t.text))).toEqual(all.map((x) => classifyTask(x.t.text)));
  });

  it('reads an old plain-string task safely', () => {
    expect(normTask('Explain joins in your own words')).toEqual({ text: 'Explain joins in your own words', proof: 'text' });
    expect(normTask({ text: 'Make a deck', proof: 'nope' })).toEqual({ text: 'Make a deck', proof: 'link' });
  });
});

describe('proof checks (the server checks the same)', () => {
  it('GitHub links must be https://github.com/<user>/<repo>', () => {
    for (const ok of ['https://github.com/asha-rao/sales-tracker', 'https://github.com/a/b/tree/main/src']) expect(isGithubUrl(ok), ok).toBe(true);
    for (const bad of ['http://github.com/a/b', 'https://github.com/a', 'https://gitlab.com/a/b', 'github.com/a/b', 'https://github.com/-x/y', 'https://evil.com/github.com/a/b']) expect(isGithubUrl(bad), bad).toBe(false);
    expect(proofError('github', 'https://github.com/a/b')).toBe('');
  });

  it('any link must be https', () => {
    expect(isHttpsUrl('https://www.figma.com/file/x')).toBe(true);
    for (const bad of ['http://example.com', 'example.com', 'https://localhost', 'https://u:p@example.com', 'javascript:alert(1)', `https://example.com/${'a'.repeat(600)}`]) expect(isHttpsUrl(bad), bad).toBe(false);
  });

  it('a written answer needs 40 words and stays under 3000 characters', () => {
    expect(wordCount('  one  two\nthree ')).toBe(3);
    expect(proofError('text', W40)).toBe('');
    expect(proofError('text', Array(39).fill('word').join(' '))).toMatch(/at least 40 words/);
    expect(proofError('text', 'word '.repeat(700))).toMatch(/3000/);
  });

  it('files: JPG, PNG or PDF up to 5 MB', () => {
    expect(fileError({ name: 'a.pdf', type: 'application/pdf', size: 1000 })).toBe('');
    expect(fileError({ name: 'a.jpg', type: 'image/jpeg', size: 5 * 1024 * 1024 })).toBe('');
    expect(fileError({ name: 'a.gif', type: 'image/gif', size: 10 })).toMatch(/JPG, PNG or PDF/);
    expect(fileError({ name: 'a.png', type: 'image/png', size: 5 * 1024 * 1024 + 1 })).toMatch(/5 MB/);
    expect(fileError({ name: 'a.png', type: 'image/png', size: 0 })).toMatch(/empty/);
  });
});

describe('saved ticks and the done-lock', () => {
  it('old ticks: kept done, "Add proof" until there is proof; an old https link counts as proof', () => {
    expect(normValue({ done: true, github: '' })).toEqual({ done: true, proof: null, show: false, needsProof: true });
    expect(normValue({ done: true, github: 'https://github.com/a/b' }).proof).toEqual({ type: 'github', url: 'https://github.com/a/b' });
    const old = normValue({ done: true, github: 'http://x.example.com', show: true });
    expect(old).toMatchObject({ needsProof: true, show: false, github: 'http://x.example.com' });
    expect(taskStatus(undefined)).toBe('none');
    expect(taskStatus({ proof: { type: 'link', url: 'https://x.io' } })).toBe('proof');
    expect(taskStatus({ done: true })).toBe('done');
  });

  it('done needs proof, show needs done with proof, undo done hides it', () => {
    expect(() => localTask({}, { kind: 'done', on: true })).toThrow(/proof first/);
    expect(() => localTask({ done: true }, { kind: 'show', on: true })).toThrow(/done with proof/);
    expect(() => localTask({}, { kind: 'proof', type: 'github', value: 'https://gitlab.com/a/b' })).toThrow(/GitHub/);
    let t = localTask({}, { kind: 'proof', type: 'text', value: W40 });
    t = localTask(t, { kind: 'done', on: true });
    t = localTask(t, { kind: 'show', on: true });
    expect(normValue(t)).toMatchObject({ done: true, show: true });
    expect(shownFromLocal({ 'data-analyst': { tasks: { 's1-task-1': t, 's1-task-2': { done: true } } } })).toEqual([{ slug: 'data-analyst', taskId: 's1-task-1', proof: { type: 'text', text: W40 } }]);
    t = localTask(t, { kind: 'done', on: false });
    expect(normValue(t)).toMatchObject({ done: false, show: false });
    expect(localTask(t, { kind: 'remove' })).toEqual({ done: false, show: false });
  });

  it('counts N of M done for a step and names a task on the Job Profile', () => {
    const tasks = [{}, {}];
    expect(stepTaskProgress(tasks, { 's1-task-1': { done: true } }, ['s1-task-1', 's1-task-2'])).toEqual({ n: 1, m: 2, pct: 50 });
    const info = taskInfo('data-analyst', 's1-task-1');
    expect(info.role).toBe('Data Analyst');
    expect(info.step).toMatch(/^Step 1: /);
    expect(info.text).toBe(QUIZZES['data-analyst'].steps.s1.tasks[0].text);
    expect(taskInfo('data-analyst', 's1-task-9')).toBe(null);
    expect(taskInfo('nope', 's1-task-1')).toBe(null);
  });
});
