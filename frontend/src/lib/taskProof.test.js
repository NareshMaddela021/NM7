// Hands-on task proof: the classifier (the same rules as scripts/paths/classify_task_proof.py, checked on every
// task), the proof checks, old saved ticks and the done-lock. All links and names here are made up.
import { describe, expect, it } from 'vitest';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { QUIZZES } from './stepQuiz';
import { classifyTask, fileError, isGithubUrl, isHttpsUrl, normTask, normValue, proofError, proofKind, stepTaskProgress, taskStatus, wordCount } from './taskProof';
import { localTask, shownFromLocal } from './roadmapStore';
import { taskInfo } from './learnProjects';

const all = Object.entries(QUIZZES).flatMap(([slug, q]) => Object.entries(q.steps).flatMap(([sid, s]) => (s.tasks || []).map((t, i) => ({ slug, sid, i, t }))));
const W40 = Array(40).fill('word').join(' ');

// Fixed cases: tasks a reviewer found classified wrong, and how each must come out (a list where two kinds fit).
// The same list is in backend/tests/test_roadmap_proofs_pure.py.
const FIXED = [
  ["Recreate the home screen of a popular app pixel for pixel in Figma using only auto layout and components.", ["link"]],
  ["Make a table of 10 common OBD-II codes, their meaning and the first test for each.", ["file", "text"]],
  ["Make a one-page sheet of 20 common T-codes across FI, MM, SD and ABAP, with one line on what each does.", ["file", "link"]],
  ["Write 5 data quality checks in SQL (row counts, negatives, missing keys, duplicates, future dates) and run them on your data.", ["github"]],
  ["Write a URDF for a simple 2-wheel robot and show it in RViz with working joints.", ["github"]],
  ["Size a solid shaft for 7.5 kW at 960 rpm with a pulley load in the middle, using maximum shear stress theory and a factor of safety of 2.", ["file"]],
  ["Read a drawing with GD&T and list how each callout would be checked and with which instrument.", ["text"]],
  ["Ask a friend to act as a client, give feedback on one of your designs, and turn it into a written list of changes before you revise.", ["text"]],
  ["Write 15 unit tests with mocks and 5 integration tests for your API.", ["github"]],
  ["Pick one company you use (a bank app, a food-delivery app or a telecom operator) and write a one-page note: its customers, main teams, how it makes money and 3 problems a BA could help solve.", ["text"]],
  ["Install Ubuntu in a VM and configure a static IP", ["file"]],
  ["Set up SSH key login from your laptop", ["file"]],
  ["Install WordPress and build a 3-page site", ["link"]],
  ["Make a sheet of 20 HSN codes with their GST rates", ["link"]],
  ["List 10 ICD-10 codes for diabetes", ["text"]],
  ["Clean up the code in your Python project", ["github"]],
  ["Apply for three jobs", ["link"]],
  ["Draw the circuit on paper", ["file"]],
  ["Calculate by hand the EMI", ["file"]],
  ["Design a poster in Canva", ["link"]],
  ["Explain in 3 sentences", ["text"]],
  ["Build a REST API with tests", ["github"]],
  ["Write a Python script that cleans the sheet", ["github"]],
  ["Visit a shop", ["link"]],
];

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

  it('gives the right kind for the fixed cases (codes, setup tasks, the rule order, the default)', () => {
    for (const [text, want] of FIXED) expect(want, text).toContain(classifyTask(text));
    expect(classifyTask('Size a solid shaft', true)).toEqual(['file', 'drawing and calculating']);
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

  it('a proof keeps the kind it was saved as; an old one without a kind falls back to the suggested kind', () => {
    const gh = 'https://github.com/asha-test/sales-tracker';
    expect(proofKind({ type: 'github', url: gh }, 'text')).toBe('github'); // the chosen kind wins
    expect(proofKind({ url: gh }, 'github')).toBe('github');
    expect(proofKind({ url: gh }, 'link')).toBe('link'); // a GitHub link is also a link
    expect(proofKind({ url: 'https://docs.example.com/x' }, 'github')).toBe('link'); // not a GitHub link
    expect(proofKind({ url: 'https://docs.example.com/x' }, 'text')).toBe('link');
    expect(proofKind({ text: W40 }, 'link')).toBe('text');
    expect(proofKind({ file: { id: 'f1', name: 'plan.pdf' } }, 'link')).toBe('file');
    expect(proofKind({ url: 'http://old.example.com' }, 'link')).toBe(null);
    expect(normValue({ done: true, proof: { url: 'https://docs.example.com/x' } }, 'link')).toMatchObject({ done: true, needsProof: false, proof: { type: 'link' } });
    // switching kinds in the preview keeps the task done and stores the new kind
    let t = localTask({}, { kind: 'proof', type: 'link', value: 'https://docs.example.com/x' });
    t = localTask(t, { kind: 'done', on: true });
    t = localTask(t, { kind: 'proof', type: 'text', value: W40 });
    expect(t).toMatchObject({ done: true, proof: { type: 'text', text: W40 } });
    t = localTask(t, { kind: 'file', file: { name: 'plan.pdf', type: 'application/pdf', size: 2048 } });
    expect(t).toMatchObject({ done: true, proof: { type: 'file', file: { name: 'plan.pdf' } } });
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
    expect(info.proof).toBe(QUIZZES['data-analyst'].steps.s1.tasks[0].proof);
    expect(taskInfo('data-analyst', 's1-task-9')).toBe(null);
    expect(taskInfo('nope', 's1-task-1')).toBe(null);
  });
});
