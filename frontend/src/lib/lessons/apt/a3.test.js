// nm7 Courses, Aptitude visually, A3 (chapters 8 to 10): the new scenes work out their own numbers (series, code,
// venn, options, plan), the new methods give the same answer both ways (series, codes, blood relations, directions,
// seating, syllogisms, pie charts, back-solving, last digits, guess value, time budget), and the course-only
// test-strategy question set is in the bank's format (content/aptitude/extra), and the certificate reads the real full
// course: all 46 lessons live and the 11 chapter quizzes (PR APT-L: now 46 of the long-format course's 120).
import { describe, expect, it } from 'vitest';
import { METHODS, SCENES, methodOf, sceneOf } from './index';
import { same } from './num';
import { chainTree, sayClue } from './methods/logic';
import { evaluate } from './methods/strategy';
import { relation } from './scenes/reasoning';
import { judge, pictures } from './scenes/venn';
import { encode, letterAt, placeOf, seriesRule } from './scenes/patterns';
import { checkTopicFile } from '../../aptitude/validate';
import EXTRA from '../../../content/aptitude/extra/topics.json';
import STRATEGY from '../../../content/aptitude/extra/questions/test-strategy.json';
import { courseById, progressOf } from '../index';
import { hasQuiz, quizProgress } from '../quiz';

const vals = (view) => sceneOf(view).values;
const agree = (m) => (typeof m.answer === 'number' ? same(m.answer, m.check) : m.answer === m.check);

describe('A3 scenes', () => {
  it('are registered', () => {
    for (const k of ['series', 'code', 'venn', 'options', 'plan']) expect(SCENES[k], k).toBeTruthy();
  });
  it('series: same gap, gaps of gaps, multiples, doubling gaps and letters', () => {
    expect(seriesRule([4, 11, 18, 25, 32])).toMatchObject({ rule: 'gap', next: 39, gap: 7 });
    expect(seriesRule([2, 5, 10, 17, 26])).toMatchObject({ rule: 'gaps2', next: 37, step: 2 });
    expect(seriesRule([7, 14, 28, 56, 112])).toMatchObject({ rule: 'times', next: 224 });
    expect(seriesRule([3, 7, 15, 31, 63])).toMatchObject({ rule: 'gapTimes', next: 127 });
    expect(seriesRule([1, 5, 2, 9]).rule).toBeNull();
    expect(vals({ kind: 'series', letters: ['B', 'D', 'F', 'H', 'J'] }).next).toBe('L');
    expect([placeOf('a'), letterAt(27), letterAt(0)]).toEqual([1, 'A', 'Z']);
    const d = sceneOf({ kind: 'series', terms: [2, 5, 10, 17, 26], show: 'gaps2', ask: true, reveal: true });
    expect(d.tracker).toContainEqual(['Gaps of the gaps', '+2, +2, +2']);
    expect(SCENES.series.check({ terms: [1, 5, 2, 9] })).toContain('the terms follow none of the known rules');
  });
  it('code: shifts go round after Z, reverse, opposite and letter places', () => {
    expect(encode('TRAIN', 'shift', 1).code).toBe('USBJO');
    expect(encode('XYZ', 'shift', 2).code).toBe('ZAB');
    expect(encode('FKHVV', 'shift', -3).code).toBe('CHESS');
    expect(encode('PILOT', 'reverse').code).toBe('TOLIP');
    expect(encode('ABZ', 'opposite').code).toBe('ZYA');
    expect(encode('BAT', 'number').code).toBe('2-1-20');
    expect(sceneOf({ kind: 'code', word: 'TRAIN', rule: 'shift', by: 1, upto: 2 }).tracker).toContainEqual(['Written as', 'US...']);
    expect(SCENES.code.check({ word: 'AB', rule: 'shift', by: 0 }).length).toBe(1);
  });
  it('venn: a conclusion follows only when every picture that fits keeps it true', () => {
    const sets = ['pens', 'books', 'bags'];
    const all = [{ q: 'all', a: 'pens', b: 'books' }, { q: 'all', a: 'books', b: 'bags' }];
    expect(judge(sets, all, { q: 'all', a: 'pens', b: 'bags' }).follows).toBe(true);
    expect(judge(sets, all, { q: 'all', a: 'bags', b: 'pens' }).follows).toBe(false);
    expect(judge(sets, all, { q: 'some', a: 'bags', b: 'pens' }).follows).toBe(true); // every group has a member
    const some = [{ q: 'some', a: 'pens', b: 'books' }, { q: 'some', a: 'books', b: 'bags' }];
    expect(judge(sets, some, { q: 'some', a: 'pens', b: 'bags' }).follows).toBe(false);
    expect(pictures(['a', 'b'], [{ q: 'no', a: 'a', b: 'b' }]).list).toEqual([[1, 2]]);
    expect(vals({ kind: 'venn', sets, statements: all, test: { q: 'no', a: 'pens', b: 'bags' } }).verdict).toBe('Does not follow');
    expect(SCENES.venn.check({ sets: ['a', 'b'], statements: [{ q: 'all', a: 'a', b: 'b' }, { q: 'no', a: 'a', b: 'b' }] })).toContain('no picture fits the statements');
  });
  it('options and plan: chance, the worth of a guess, seconds per question', () => {
    const v = { kind: 'options', q: 'x', options: ['1', '2', '3', '4'], answer: 1, crossed: [2, 3], plus: 1, minus: 0.25 };
    expect(vals(v)).toMatchObject({ left: 2, chance: 50, worth: 0.375 });
    expect(SCENES.options.check({ ...v, crossed: [1] })).toContain('never cross out the right answer');
    expect(vals({ kind: 'plan', minutes: 30, questions: 25, reserve: 5 }).perQuestion).toBe(60);
    const p = vals({ kind: 'plan', minutes: 60, sections: [{ name: 'Quant', questions: 20 }, { name: 'Verbal', questions: 40 }] });
    expect(p).toMatchObject({ perQuestion: 60, 'minutes.Quant': 20, 'minutes.Verbal': 40 });
    expect(SCENES.plan.check({ minutes: 60, sections: [{ name: 'A', questions: 5, minutes: 30 }] })).toContain('section minutes and review time must add up to the test minutes');
  });
});

describe('A3 methods: the same answer both ways', () => {
  it('are registered and agree on varied inputs', () => {
    for (const k of ['nextTerm', 'codeWord', 'relationOf', 'walkHome', 'seatSolve', 'syllogism', 'pieAngle', 'pieValue', 'backSolve', 'lastDigitCheck', 'guessValue', 'timePlan']) expect(METHODS[k], k).toBeTruthy();
    const cases = [
      ['nextTerm', { terms: [1, 4, 9, 16, 25] }, 36], ['nextTerm', { terms: [729, 243, 81, 27, 9] }, 3], ['nextTerm', { letters: ['C', 'F', 'I', 'L', 'O'] }, 'R'],
      ['codeWord', { example: ['KITE', 'NLWH'], word: 'SAFE' }, 'VDIH'], ['codeWord', { example: ['ABC', 'ZYX'], word: 'MAP' }, 'NZK'], ['codeWord', { example: ['WATER', 'RETAW'], word: 'JUICE' }, 'ECIUJ'],
      ['walkHome', { start: 'W', moves: [{ go: 'W', km: 30 }, { turn: 'right', km: 40 }] }, 50], ['walkHome', { start: 'S', moves: [{ go: 'S', km: 4 }, { turn: 'right', km: 4 }], want: 'from' }, 'south-west'],
      ['pieAngle', { value: 30, total: 120 }, 90], ['pieValue', { angle: 72, total: 5000, unit: '₹' }, 1000],
      ['backSolve', { options: [60, 75, 96, 108], f: 'x * 1.2', target: 90, solve: '90 / 1.2' }, 75], ['lastDigitCheck', { a: 47, b: 23, options: [1083, 1081, 1087] }, 1081],
      ['guessValue', { options: 4, plus: 1, minus: 0.25 }, 0.0625], ['timePlan', { minutes: 60, questions: 60 }, 60],
    ];
    for (const [name, args, want] of cases) {
      const m = methodOf({ name, args });
      expect(agree(m), `${name} ${JSON.stringify(args)}: ${m.answer} vs ${m.check}`).toBe(true);
      expect(typeof want === 'number' ? same(m.answer, want) : m.answer === want, `${name}: ${m.answer}`).toBe(true);
      expect(m.short.length && m.long.length).toBeTruthy();
    }
  });
  it('blood relations: the sentence\'s own small tree agrees with the drawn one, an only son goes back down', () => {
    const t = chainTree('f', ['father', 'father', 'only son']);
    expect(relation(t.view, t.start, t.end)).toBe('father');
    const u = chainTree('m', ['father', 'brother', 'son']);
    expect(relation(u.view, u.start, u.end)).toBe('cousin');
    const w = chainTree('m', ['sister', 'husband']);
    expect(relation(w.view, w.start, w.end)).toBe('brother-in-law');
  });
  it('seating: each clue cuts the orders, and too few clues say so', () => {
    const names = ['P', 'Q', 'R', 'S', 'T'];
    const ok = methodOf({ name: 'seatSolve', args: { names, clues: [['at', 'R', 3], ['at', 'P', 1], ['right', 'Q', 'R'], ['notNext', 'T', 'P']], ask: { who: 'R', side: 'left' } } });
    expect([ok.answer, ok.check]).toEqual(['S', 'S']);
    expect(ok.short[0]).toBe('R in seat 3 from your left: 24 orders left');
    const loose = methodOf({ name: 'seatSolve', args: { names, clues: [['at', 'R', 3]], ask: { who: 'R', side: 'left' } } });
    expect(loose.answer).toBe('cannot be told');
    const south = methodOf({ name: 'seatSolve', args: { names: ['A', 'B', 'C'], facing: 'south', clues: [['at', 'A', 1], ['at', 'B', 2]], ask: { who: 'B', side: 'left' } } });
    expect(south.answer).toBe('C'); // facing you: their left is your right
    expect(sayClue(['gap', 'A', 'B', 2])).toBe('2 between A and B');
  });
  it('syllogisms: one or two conclusions, worked by pictures and by people in groups', () => {
    const m = methodOf({ name: 'syllogism', args: { sets: ['a', 'b', 'c'], statements: [{ q: 'some', a: 'a', b: 'b' }, { q: 'no', a: 'b', b: 'c' }], tests: [{ q: 'someNot', a: 'a', b: 'c' }, { q: 'no', a: 'a', b: 'c' }] } });
    expect([m.answer, m.check]).toEqual(['Only I follows', 'Only I follows']);
  });
  it('the small sum reader for back-solving', () => {
    expect(evaluate('x - (50 - x)', 32)).toBe(14);
    expect(evaluate('(50 + 14) / 2')).toBe(32);
    expect(evaluate('-x * 2 + 1', 3)).toBe(-5);
    expect(() => evaluate('x ^ 2', 1)).toThrow();
  });
});

describe('course-only test-strategy questions', () => {
  it('are in the bank format with the planned counts', () => {
    const meta = EXTRA.topics.find((t) => t.id === 'test-strategy');
    expect(meta).toBeTruthy();
    expect(checkTopicFile(STRATEGY, 'test-strategy', { meta })).toEqual([]);
  });
});

describe('A3 certificate', () => {
  // PR APT-L: the course is now 120 lessons in 22 chapters; the certificate stays on its first rule (the 46 first
  // lessons and the 11 old chapter quizzes, backend catalog.CERT_LESSONS and CERT_QUIZZES) until the whole course is in
  it('the 46 first lessons are all live in the 120; every chapter has its quiz, and the 11 old quiz files stay', () => {
    const c = courseById('aptitude');
    expect(c.certificate?.title).toBe('Aptitude, visually');
    expect(c.lessons).toHaveLength(120);
    const first = c.lessons.filter((l) => /^aptitude-\d+-\d+$/.test(l.id));
    expect(first).toHaveLength(46);
    expect(first.every((l) => l.live)).toBe(true);
    const quizzes = c.chapters.map((ch) => ch.quiz);
    expect(quizzes).toEqual(Array.from({ length: 22 }, (_, n) => `aptitude-q${21 + n}`));
    for (const q of quizzes) expect(hasQuiz('aptitude', q), q).toBe(true);
    for (let n = 0; n <= 10; n += 1) expect(hasQuiz('aptitude', `aptitude-q${n}`)).toBe(true); // passes stay counted
    const done = Object.fromEntries(first.map((l) => [l.id, 1]));
    expect(progressOf(first, done)).toMatchObject({ done: 46, total: 46 });
    const passed = Object.fromEntries(quizzes.map((q) => [q, { passed: true }]));
    expect(quizProgress(c, passed)).toEqual({ done: 22, total: 22 });
    const oneShort = Object.fromEntries(quizzes.slice(0, -1).map((q) => [q, { passed: true }]));
    expect(quizProgress(c, oneShort)).toEqual({ done: 21, total: 22 });
  });
});
