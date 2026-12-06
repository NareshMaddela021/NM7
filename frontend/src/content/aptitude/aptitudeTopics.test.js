// Every Placement aptitude topic file in the app (content/aptitude/questions/*.json): 40 easy, 40 medium and 20 hard
// questions, every field there, 4 distinct options, the answer in range and spread over A to D, every wrong option
// explained, similar ids in the same topic, reading passages present, DI data well formed, and no outside sites,
// links or emoji. Topics not written yet are skipped. The test fixture (lib/aptitude/testFixture.json) proves the
// checks pass on good questions and catch broken ones.
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import { checkTopicFile } from '../../lib/aptitude/validate';
import FIXTURE from '../../lib/aptitude/testFixture.json';
import TOPICS from './topics.json';

const here = dirname(fileURLToPath(import.meta.url));
const read = (p) => JSON.parse(readFileSync(join(here, p), 'utf8'));
const list = (dir) => { try { return readdirSync(join(here, dir)).filter((f) => f.endsWith('.json')).map((f) => f.replace(/\.json$/, '')); } catch { return []; } };
const files = list('questions');

describe('topics.json', () => {
  it('has the 20 planned topics in four groups with the 40 / 40 / 20 plan', () => {
    expect(TOPICS.plan).toEqual({ easy: 40, medium: 40, hard: 20 });
    expect(TOPICS.groups.map((g) => g.id)).toEqual(['quant', 'reasoning', 'verbal', 'di']);
    expect(TOPICS.topics.map((t) => t.id)).toEqual([
      'percentages', 'profit-loss', 'ratio-proportion', 'averages-ages', 'time-work', 'time-speed-distance', 'interest', 'pnc-probability',
      'series', 'coding-decoding', 'blood-relations', 'directions', 'seating', 'syllogisms', 'puzzles',
      'reading-comprehension', 'sentence-correction', 'vocabulary', 'di-tables', 'di-charts',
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
    expect(checkTopicFile(good, 'percentages', { full: true }).join()).toMatch(/1 medium questions, planned 40/);
    const chart = FIXTURE.questions['di-charts'];
    const bad = checkTopicFile(chart.map((q, k) => (k ? q : { ...q, data: { chart: { ...q.data.chart, labels: ['a', 'b'] } } })), 'di-charts', { full: false });
    expect(bad.join()).toMatch(/one value per label/);
    const rc = checkTopicFile(FIXTURE.questions['reading-comprehension'], 'reading-comprehension', { full: false, passages: {} });
    expect(rc.join()).toMatch(/passage rc-library/);
  });
});
