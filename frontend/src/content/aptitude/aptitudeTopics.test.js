// Every Placement aptitude topic file in the app (content/aptitude/questions/*.json): 40 easy, 40 medium and 20 hard
// questions (Pseudocode: 120 / 120 / 60, Cloud: 24 / 24 / 12, AI literacy: 16 / 16 / 8), every field there, 4 distinct options, the answer in range and spread over A to D, every wrong option
// explained, similar ids in the same topic, reading passages present, DI data well formed, and no outside sites,
// links or emoji. Topics not written yet are skipped. The test fixture (lib/aptitude/testFixture.json) proves the
// checks pass on good questions and catch broken ones.
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import { checkTopicFile } from '../../lib/aptitude/validate';
import { aptTopics } from '../../lib/aptitude';
import FIXTURE from '../../lib/aptitude/testFixture.json';
import TOPICS from './topics.json';

const here = dirname(fileURLToPath(import.meta.url));
const read = (p) => JSON.parse(readFileSync(join(here, p), 'utf8'));
const list = (dir) => { try { return readdirSync(join(here, dir)).filter((f) => f.endsWith('.json')).map((f) => f.replace(/\.json$/, '')); } catch { return []; } };
const files = list('questions');

describe('topics.json', () => {
  it('has the 26 planned topics in six groups with the 40 / 40 / 20 plan (Pseudocode, Cloud and AI literacy: their own)', () => {
    expect(TOPICS.plan).toEqual({ easy: 40, medium: 40, hard: 20 });
    expect(TOPICS.groups.map((g) => g.id)).toEqual(['quant', 'reasoning', 'verbal', 'di', 'programming', 'technical']);
    expect(TOPICS.topics.map((t) => t.id)).toEqual([
      'percentages', 'profit-loss', 'ratio-proportion', 'averages-ages', 'time-work', 'time-speed-distance', 'interest', 'pnc-probability',
      'series', 'coding-decoding', 'blood-relations', 'directions', 'seating', 'syllogisms', 'puzzles',
      'reading-comprehension', 'sentence-correction', 'vocabulary', 'di-tables', 'di-charts', 'pseudocode',
      'ms-office', 'networking-security', 'cloud', 'cs-fundamentals', 'ai-literacy',
    ]);
    expect(TOPICS.topics.filter((t) => t.plan).map((t) => [t.id, t.plan])).toEqual([
      ['pseudocode', { easy: 120, medium: 120, hard: 60 }],
      ['cloud', { easy: 24, medium: 24, hard: 12 }],
      ['ai-literacy', { easy: 16, medium: 16, hard: 8 }],
    ]);
    for (const t of TOPICS.topics) {
      expect(TOPICS.groups.some((g) => g.id === t.group), t.id).toBe(true);
      expect(t.name && t.line, t.id).toBeTruthy();
    }
  });
  it('only has question and passage files for planned topics', () => {
    const ids = new Set(TOPICS.topics.map((t) => t.id));
    for (const f of [...files, ...list('passages')]) expect(ids.has(f), f).toBe(true);
  });
  it('switches a topic live only when its questions are in', () => {
    for (const t of TOPICS.topics.filter((x) => x.live)) expect(files, t.id).toContain(t.id);
  });
});

describe.each(files.map((f) => [f]))('aptitude topic %s', (topic) => {
  it('is complete and well formed', () => {
    const passages = existsSync(join(here, `passages/${topic}.json`)) ? read(`passages/${topic}.json`) : {};
    expect(checkTopicFile(read(`questions/${topic}.json`), topic, { passages })).toEqual([]);
  });
});

describe('the checks themselves (test fixture)', () => {
  it('passes every fixture topic', () => {
    for (const [topic, qs] of Object.entries(FIXTURE.questions)) {
      expect(checkTopicFile(qs, topic, { full: false, passages: FIXTURE.passages[topic] || {} }), topic).toEqual([]);
    }
  });
  it('catches broken questions', () => {
    const good = FIXTURE.questions.percentages;
    const broken = (patch) => checkTopicFile(good.map((q, k) => (k ? q : { ...q, ...patch })), 'percentages', { full: false });
    expect(broken({ options: ['₹680', '₹ 680', '₹785', '₹920'] }).join()).toMatch(/not distinct/);
    expect(broken({ answer: 4 }).join()).toMatch(/answer must be 0..3/);
    expect(broken({ distractors: { 1: 'x' } }).join()).toMatch(/distractors/);
    expect(broken({ mistake: { option: 0, text: 'x' } }).join()).toMatch(/mistake/);
    expect(broken({ similar: ['apt-percentages-e9', 'apt-percentages-e2'] }).join()).toMatch(/similar apt-percentages-e9/);
    expect(broken({ hints: ['one'] }).join()).toMatch(/3 hints/);
    expect(broken({ text: 'From www.example.com' }).join()).toMatch(/outside site/);
    expect(broken({ text: 'Asked by Acme last year' }).join()).toMatch(/outside site/);
    expect(broken({ data: { table: { caption: 'x', columns: ['a', 'b'], rows: [[1, 2]] } } }).join()).toMatch(/only DI/);
    expect(broken({ solution: 'Right \u2714' }).join()).toMatch(/emoji/);
    expect(broken({ code: 'Print 1' }).join()).toMatch(/only pseudocode and technical questions carry code/);
    const code = FIXTURE.questions.pseudocode;
    const badCode = (patch) => checkTopicFile(code.map((q, k) => (k ? q : { ...q, ...patch })), 'pseudocode', { full: false }).join();
    expect(badCode({ code: '' })).toMatch(/needs code/);
    expect(badCode({ code: 'x'.repeat(80) })).toMatch(/72 characters/);
    expect(badCode({ code: 'if (a)\n\tPrint a' })).toMatch(/no tabs/);
    expect(checkTopicFile(code, 'pseudocode', { full: true }).join()).toMatch(/2 easy questions, planned 120/);
    expect(checkTopicFile(good, 'percentages', { full: true }).join()).toMatch(/1 medium questions, planned 40/);
    const chart = FIXTURE.questions['di-charts'];
    const bad = checkTopicFile(chart.map((q, k) => (k ? q : { ...q, data: { chart: { ...q.data.chart, labels: ['a', 'b'] } } })), 'di-charts', { full: false });
    expect(bad.join()).toMatch(/one value per label/);
    const rc = checkTopicFile(FIXTURE.questions['reading-comprehension'], 'reading-comprehension', { full: false, passages: {} });
    expect(rc.join()).toMatch(/passage rc-library/);
  });
});

// Pseudocode: every snippet's answer was printed by its Python translation when the topic was built
// (scripts/aptitude/build_topic.py, which writes scripts/aptitude/verified/pseudocode.json beside the app's file).
// Without Python these tests re-check that record: the same ids and levels, the snippet the learner sees is the one
// that was run (SHA-256), and the printed output is the stored answer and no other option. With python3 (always on CI,
// where it is required), the builder also re-runs all 300 translations and fails if either file is out of date.
const VERIFIED = fileURLToPath(new URL('../../../../scripts/aptitude/verified/pseudocode.json', import.meta.url));
const BUILDER = fileURLToPath(new URL('../../../../scripts/aptitude/build_topic.py', import.meta.url));
const SOURCE = fileURLToPath(new URL('../../../../scripts/aptitude/topics/pseudocode.py', import.meta.url));
const SUBTOPICS = ['operators', 'conditionals', 'loops', 'functions', 'arrays-strings', 'bitwise', 'division-modulo', 'scope', 'oop'];
const same = (a, b) => String(a).trim().split(/\s+/).join(' ') === String(b).trim().split(/\s+/).join(' ');
const python = spawnSync('python3', ['--version']).status === 0;

describe('pseudocode topic', () => {
  const qs = read('questions/pseudocode.json');
  const verified = JSON.parse(readFileSync(VERIFIED, 'utf8'));
  const byId = new Map(verified.map((v) => [v.id, v]));

  it('has 120 easy, 120 medium and 60 hard questions, every one with code', () => {
    expect(['easy', 'medium', 'hard'].map((lv) => qs.filter((q) => q.level === lv).length)).toEqual([120, 120, 60]);
    for (const q of qs) expect(typeof q.code === 'string' && q.code.includes('\n'), q.id).toBe(true);
  });
  it('every answer is what the Python translation printed (and no other option is)', () => {
    expect(verified.map((v) => v.id)).toEqual(qs.map((q) => q.id));
    for (const q of qs) {
      const v = byId.get(q.id);
      expect(v.level, q.id).toBe(q.level);
      expect(v.code_sha256, `${q.id}: the code differs from the code that was run`).toBe(createHash('sha256').update(q.code, 'utf8').digest('hex'));
      expect(typeof v.python === 'string' && v.python.length > 0, q.id).toBe(true);
      expect(q.options.map((o, k) => (same(o, v.output) ? k : -1)).filter((k) => k >= 0), `${q.id}: printed ${v.output}`).toEqual([q.answer]);
    }
  });
  it('has 4 different options in every question', () => {
    for (const q of qs) expect(new Set(q.options.map((o) => o.trim())).size, q.id).toBe(4);
  });
  it('covers every subtopic at every level', () => {
    const count = (sub, lv) => verified.filter((v) => v.subtopic === sub && v.level === lv).length;
    expect([...new Set(verified.map((v) => v.subtopic))].sort()).toEqual([...SUBTOPICS].sort());
    for (const sub of SUBTOPICS) for (const lv of ['easy', 'medium', 'hard']) expect(count(sub, lv), `${sub} ${lv}`).toBeGreaterThanOrEqual(6);
  });
  it('is a live practice topic with the conventions stated in its intro', () => {
    const t = aptTopics().find((x) => x.id === 'pseudocode');
    expect(t).toMatchObject({ group: 'programming', name: 'Pseudocode', available: true, live: true, total: 300 });
    for (const rule of ['-7 / 2 is -3', '-7 mod 3 is -1', 'start at index 0', 'includes both ends', 'by value', 'C precedence', 'static']) {
      expect(t.intro, rule).toContain(rule);
    }
  });
  it.skipIf(!python && !process.env.CI)('re-runs every Python translation (the build is up to date)', () => {
    expect(python, 'python3 is needed on CI to re-run the pseudocode translations').toBe(true);
    const r = spawnSync('python3', [BUILDER, 'pseudocode', SOURCE, '--balance', '--verify'], { encoding: 'utf8', timeout: 120000, env: { ...process.env, PYTHONDONTWRITEBYTECODE: '1' } });
    expect(r.stdout + r.stderr).toMatch(/verify OK: 300 questions/);
    expect(r.status).toBe(0);
  }, 130000);
});

// Technical (MS Office, Networking and security, Cloud, CS fundamentals, AI literacy): written in
// scripts/aptitude/topics/<topic>.py. The builder works out every answer a program can (Excel formulas with its
// spreadsheet evaluator, subnetting with Python's ipaddress, SQL on SQLite, unambiguous complexity by running the code)
// and refuses near-duplicate questions across the five topics. With python3 (always on CI) each topic is re-built here
// with --verify, which re-runs those checks and fails if the app's file is out of date.
const TECH = { 'ms-office': 100, 'networking-security': 100, cloud: 60, 'cs-fundamentals': 100, 'ai-literacy': 40 };

describe('technical topics', () => {
  it('are live in the Technical group with the planned counts, about 40 / 40 / 20 by level', () => {
    for (const [id, n] of Object.entries(TECH)) {
      const t = aptTopics().find((x) => x.id === id);
      expect(t, id).toMatchObject({ group: 'technical', available: true, live: true, total: n });
      const qs = read(`questions/${id}.json`);
      expect(qs, id).toHaveLength(n);
      expect(['easy', 'medium', 'hard'].map((lv) => qs.filter((q) => q.level === lv).length), id).toEqual([n * 0.4, n * 0.4, n * 0.2]);
    }
  });
  it('show SQL and code snippets as code blocks that fit a phone', () => {
    const cs = read('questions/cs-fundamentals.json');
    const withCode = cs.filter((q) => q.code);
    expect(withCode.length).toBeGreaterThanOrEqual(20);
    expect(withCode.some((q) => q.code.includes('SELECT'))).toBe(true);
    expect(withCode.some((q) => q.code.includes('def f(n):'))).toBe(true);
  });
  it('never repeat a question text across the five topics', () => {
    const norm = (q) => `${q.text}\n${q.code || ''}`.toLowerCase().replace(/\*\*/g, '').replace(/[^a-z0-9]+/g, ' ').trim();
    const all = Object.keys(TECH).flatMap((id) => read(`questions/${id}.json`).map(norm));
    expect(new Set(all).size).toBe(all.length);
  });
});

describe.skipIf(!python && !process.env.CI)('technical topics, re-built with python3', () => {
  it.each(Object.entries(TECH))('re-checks %s with the builder (--verify)', (id, n) => {
    expect(python, 'python3 is needed on CI to re-check the technical topics').toBe(true);
    const source = fileURLToPath(new URL(`../../../../scripts/aptitude/topics/${id}.py`, import.meta.url));
    const r = spawnSync('python3', [BUILDER, id, source, '--balance', '--verify'], { encoding: 'utf8', timeout: 120000, env: { ...process.env, PYTHONDONTWRITEBYTECODE: '1' } });
    expect(r.stdout + r.stderr).toMatch(new RegExp(`verify OK: ${n} questions`));
    expect(r.status).toBe(0);
  }, 130000);
});
