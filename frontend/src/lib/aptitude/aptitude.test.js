// Placement aptitude engine: topics and groups, live topics, ids, lazy loading, test sets and scoring.
import { afterEach, describe, expect, it } from 'vitest';
import FIXTURE from './testFixture.json';
import {
  GROUPS, LIVE_TOPICS, PER_TOPIC, PSEUDOCODE_TOPIC, TEST_KINDS, TOTAL_QUESTIONS, _setSourcesForTests, aptLive, aptTopicById, aptTopics, clock, idOrder, levelMix,
  levelOfId, loadPassages, loadTopic, passageGroup, pickSet, planOf, rng, scoreTest, stateOf, topicOfId, topicsByGroup, notRightText, STATE_LABEL,
} from './index';

afterEach(() => _setSourcesForTests());

describe('topics', () => {
  it('has 26 topics in 6 groups, 100 questions each unless planned otherwise, and all 26 topics live', () => {
    expect(aptTopics()).toHaveLength(26);
    expect(PER_TOPIC).toBe(100);
    expect(GROUPS.map((g) => g.name)).toEqual(['Quantitative aptitude', 'Logical reasoning', 'Verbal ability', 'Data interpretation', 'Programming logic', 'Technical']);
    expect(topicsByGroup().map((g) => g.topics.length)).toEqual([8, 7, 3, 2, 1, 5]);
    expect([...LIVE_TOPICS].sort()).toEqual(['ai-literacy', 'averages-ages', 'blood-relations', 'cloud', 'coding-decoding', 'cs-fundamentals', 'di-charts', 'di-tables', 'directions', 'interest', 'ms-office', 'networking-security', 'percentages', 'pnc-probability', 'profit-loss', 'pseudocode', 'puzzles', 'ratio-proportion', 'reading-comprehension', 'seating', 'sentence-correction', 'series', 'syllogisms', 'time-speed-distance', 'time-work', 'vocabulary']);
    expect(aptLive()).toBe(true);
  });
  it('counts each topic by its own plan: 2,700 questions in all', () => {
    expect(PSEUDOCODE_TOPIC).toBe('pseudocode');
    expect(planOf('pseudocode')).toEqual({ easy: 120, medium: 120, hard: 60 });
    expect(planOf('percentages')).toEqual({ easy: 40, medium: 40, hard: 20 });
    expect(aptTopicById('pseudocode')).toMatchObject({ total: 300, group: 'programming' });
    expect(aptTopicById('seating').total).toBe(100);
    expect(planOf('cloud')).toEqual({ easy: 24, medium: 24, hard: 12 });
    expect(planOf('ai-literacy')).toEqual({ easy: 16, medium: 16, hard: 8 });
    expect(aptTopicById('ms-office')).toMatchObject({ total: 100, group: 'technical' });
    expect(TOTAL_QUESTIONS).toBe(2700);
    expect(aptTopics().reduce((n, t) => n + t.total, 0)).toBe(TOTAL_QUESTIONS);
  });
  it('a topic is available with its file, and live only when also listed', () => {
    _setSourcesForTests({ questions: { percentages: FIXTURE.questions.percentages, seating: FIXTURE.questions.seating }, live: ['percentages', 'vocabulary'] });
    expect(aptTopicById('percentages')).toMatchObject({ available: true, live: true, group: 'quant' });
    expect(aptTopicById('seating')).toMatchObject({ available: true, live: false });
    expect(aptTopicById('vocabulary')).toMatchObject({ available: false, live: false }); // listed but no file: not live
    expect(aptLive()).toBe(true);
    expect(aptTopicById('nope')).toBeNull();
  });
  it('loads a topic in id order, and passages', async () => {
    _setSourcesForTests({ questions: { percentages: [...FIXTURE.questions.percentages].reverse() }, passages: FIXTURE.passages });
    expect((await loadTopic('percentages')).map((q) => q.id)).toEqual(['apt-percentages-e1', 'apt-percentages-e2', 'apt-percentages-m1']);
    expect(await loadTopic('series')).toEqual([]);
    expect(Object.keys(await loadPassages('reading-comprehension'))).toEqual(['rc-library']);
    expect(await loadPassages('series')).toEqual({});
  });
  it('reads ids', () => {
    expect(topicOfId('apt-time-speed-distance-h12')).toBe('time-speed-distance');
    expect(levelOfId('apt-di-charts-m3')).toBe('medium');
    expect(topicOfId('sql-joins-e1')).toBe('');
    expect(['apt-x-h1', 'apt-x-m10', 'apt-x-e2', 'apt-x-m9'].sort(idOrder)).toEqual(['apt-x-e2', 'apt-x-m9', 'apt-x-m10', 'apt-x-h1']);
    expect(clock(75)).toBe('1:15');
    expect(clock(3725)).toBe('1:02:05');
  });
});

describe('test sets', () => {
  const pool = (topic, n) => Array.from({ length: n }, (_, k) => {
    const lv = k < n * 0.4 ? 'easy' : k < n * 0.8 ? 'medium' : 'hard';
    return { id: `apt-${topic}-${lv[0]}${k}`, topic, level: lv, answer: 0 };
  });
  it('mixed: 20 questions in 25 minutes, across the topics in turn, 8 / 8 / 4 by level, no repeats', () => {
    expect(TEST_KINDS.mixed).toMatchObject({ count: 20, seconds: 1500 });
    expect(TEST_KINDS.topic).toMatchObject({ count: 10, seconds: 720 });
    expect(levelMix(20)).toEqual({ easy: 8, medium: 8, hard: 4 });
    expect(levelMix(10)).toEqual({ easy: 4, medium: 4, hard: 2 });
    const set = pickSet({ percentages: pool('percentages', 100), series: pool('series', 100), 'di-tables': pool('di-tables', 100), vocabulary: pool('vocabulary', 100) }, 20, 7);
    expect(set).toHaveLength(20);
    expect(new Set(set.map((q) => q.id)).size).toBe(20);
    const per = (k, v) => set.filter((q) => q[k] === v).length;
    expect([per('level', 'easy'), per('level', 'medium'), per('level', 'hard')]).toEqual([8, 8, 4]);
    for (const t of ['percentages', 'series', 'di-tables', 'vocabulary']) expect(per('topic', t)).toBe(5);
    expect(pickSet({ percentages: pool('percentages', 100) }, 20, 7).map((q) => q.id)).toEqual(pickSet({ percentages: pool('percentages', 100) }, 20, 7).map((q) => q.id)); // same seed, same set
  });
  it('a small pool gives what it has, never a repeat', () => {
    const set = pickSet({ percentages: FIXTURE.questions.percentages }, 10, 3);
    expect(set).toHaveLength(3);
    expect(pickSet({}, 10, 1)).toEqual([]);
    const r = rng(5);
    expect(r()).toBeGreaterThanOrEqual(0);
  });
});

describe('scoring', () => {
  const qs = FIXTURE.questions;
  const items = [
    { q: qs.percentages[0], choice: 0, seconds: 30 }, // right
    { q: qs.percentages[1], choice: 0, seconds: 40 }, // wrong
    { q: qs.percentages[2], choice: null, seconds: 10 }, // skipped
    { q: qs.seating[0], choice: 0, seconds: 50 }, // right
    { q: qs.seating[1], choice: 2, seconds: 20 }, // right
  ];
  it('score, accuracy, skipped and the average time per question', () => {
    const r = scoreTest(items, 200);
    expect(r).toMatchObject({ total: 5, right: 3, wrong: 1, skipped: 1, answered: 4, accuracy: 75, usedSeconds: 200, avgSeconds: 40 });
    expect(scoreTest(items).usedSeconds).toBe(150);
    expect(items.map(stateOf)).toEqual(['right', 'wrong', 'skipped', 'right', 'right']);
  });
  it('topic-wise rows and what to practise next (weakest first, with the level got wrong or skipped most)', () => {
    const r = scoreTest(items, 200);
    expect(r.topics.map((t) => [t.topic, t.right, t.total, t.pct])).toEqual([['percentages', 1, 3, 33], ['seating', 2, 2, 100]]);
    expect(r.next).toEqual([{ topic: 'percentages', level: 'easy', wrong: 1, skipped: 1, notReached: 0, pct: 33 }]);
    expect(notRightText(r.next[0])).toBe('1 wrong, 1 skipped');
    expect(scoreTest(items.filter((x) => stateOf(x) === 'right')).next).toEqual([]);
    expect(scoreTest([]).accuracy).toBe(0);
  });
  it('a question never shown is not reached; one shown and left is skipped; an old item without seen is skipped', () => {
    const more = [
      { q: qs.percentages[0], choice: null, seconds: 12, seen: true },
      { q: qs.percentages[1], choice: null, seconds: 0, seen: false },
      { q: qs.percentages[2], choice: null, seconds: 0, seen: false },
      { q: qs.seating[0], choice: null, seconds: 0 },
    ];
    expect(more.map(stateOf)).toEqual(['skipped', 'not-reached', 'not-reached', 'skipped']);
    const r = scoreTest(more, 60);
    expect(r).toMatchObject({ total: 4, right: 0, wrong: 0, skipped: 2, notReached: 2, answered: 0 });
    expect(r.next.map(notRightText)).toEqual(['1 skipped, 2 not reached', '1 skipped']);
    expect(more.map((x) => STATE_LABEL[stateOf(x)])).toEqual(['Skipped', 'Not reached', 'Not reached', 'Skipped']);
  });
  it('groups reading questions by passage', () => {
    const rc = qs['reading-comprehension'];
    expect(passageGroup(rc, rc[1])).toHaveLength(3);
    expect(passageGroup(rc, qs.percentages[0])).toEqual([]);
  });
});
