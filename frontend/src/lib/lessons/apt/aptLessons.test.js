// nm7 Courses, Aptitude visually: every lesson file (content/courses/aptitude/lessons/*.json). For each lesson:
//   - its place in course.json (id, chapter counted from 0, number, title), 5 to 9 steps with known labels, at least
//     one Guess and one Common mistake step (key "mistake"), exactly one "Where it's used" box, New words, 2 to 4 key points and recap lines;
//   - every step's view is a known scene with good data, and its tracker shows; the numbers come from compute(), so
//     a Guess's right option must be the value its `verify` names on the step's last view;
//   - at least one Shortcut vs long way panel, and every panel's method gives the same answer both ways;
//   - Try it: a clock of about 45 s, the method's answer is the right answer, listed wrong answers are wrong and
//     distinct, and there is a hint;
//   - Practise: 3 distinct Placement aptitude questions that exist (the 26-topic bank or a course-only set);
//   - no links out and no emoji or arrow characters.
// A2 and A3 add lesson files; this test picks them up with no change.
// PR APT-L: the course is now the long-format Aptitude course (22 chapters from 1, 120 planned lessons; the 46 first
// lessons keep their ids, aptitude-<old chapter from 0>-<n>, and sit in their new places; a new lesson is
// aptitude-n<chapter>-<n>). A long-format lesson (one with a course file in content/aptitudecourse/lessons, like 3.2)
// has words (Telugu first, lib/aptitudecourse/content.test.js) in place of newWords, and its practice questions and
// assignment in that course file in place of Try it and the 3 Placement aptitude questions.
import { readFileSync, readdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import { LABELS } from '../engine';
import { SCENES, judgeTry, methodOf, readNumber, sceneOf, shortcutOf, stepViews } from './index';
import { same } from './num';
import COURSE from '../../../content/courses/aptitude/course.json';

const FILES = import.meta.glob('../../../content/courses/aptitude/lessons/*.json', { eager: true, import: 'default' });
const LESSONS = Object.entries(FILES).map(([path, lesson]) => ({ file: path.split('/').pop().replace(/\.json$/, ''), lesson }));
const dir = (p) => fileURLToPath(new URL(p, import.meta.url));
const bankIn = (p) => { try { return readdirSync(dir(p)).filter((f) => f.endsWith('.json')).flatMap((f) => JSON.parse(readFileSync(dir(`${p}/${f}`), 'utf8'))); } catch { return []; } };
const BANK = new Map([...bankIn('../../../content/aptitude/questions'), ...bankIn('../../../content/aptitude/extra/questions')].map((q) => [q.id, q]));
const BANNED = /[\u2190-\u21FF\u2300-\u23FF\u2460-\u24FF\u25A0-\u25FF\u2600-\u27BF\u2900-\u297F\u2B00-\u2BFF\u{1F000}-\u{1FAFF}]|\uFE0F|\u20E3/u;
const first = COURSE.chapterBase ?? 1;
const LONG = new Set(Object.keys(import.meta.glob('../../../content/aptitudecourse/lessons/*.json')).map((p) => p.split('/').pop().replace(/\.json$/, '')));
const planned = new Map(COURSE.chapters.flatMap((ch, ci) => ch.lessons.map((l, li) => [l.id, { chapter: ci + first, n: li + 1, title: l.title }])));

/** A Guess option equals a value: as numbers when both read as numbers, else the same words. */
const matches = (option, value) => {
  const n = readNumber(option);
  if (typeof value === 'number' && n !== null) return same(n, value);
  return String(option).trim().toLowerCase() === String(value).trim().toLowerCase();
};

describe('the course plan', () => {
  it('has 120 lessons in 22 chapters from 1: the 46 first lessons keep their ids, the new ones are aptitude-n<chapter>-<n>', () => {
    expect(COURSE.chapterBase).toBeUndefined();
    expect(COURSE.chapters).toHaveLength(22);
    expect(planned.size).toBe(120);
    const old = [...planned.keys()].filter((id) => /^aptitude-\d+-\d+$/.test(id));
    expect(old).toHaveLength(46);
    for (const [id, p] of planned) if (!old.includes(id)) expect(id).toBe(`aptitude-n${p.chapter}-${p.n}`);
  });
  it('every lesson file is planned', () => {
    expect(LESSONS.length).toBeGreaterThan(0);
    for (const x of LESSONS) expect(planned.has(x.file), x.file).toBe(true);
  });
});

describe.each(LESSONS.map((x) => [x.file, x]))('%s', (_, { file, lesson }) => {
  it('a long-format lesson has no Try it or old Practise (its questions are in its course file)', () => {
    if (LONG.has(file)) expect([lesson.tryIt, lesson.practice, lesson.newWords]).toEqual([undefined, undefined, undefined]);
    else expect(lesson.words).toBeUndefined();
  });

  it('sits where course.json says, with 5 to 9 steps, a Guess, a Common mistake and one Where it is used', () => {
    expect(lesson.id).toBe(file);
    const p = planned.get(file);
    expect([lesson.course, lesson.chapter, lesson.n, lesson.title]).toEqual(['aptitude', p.chapter, p.n, p.title]);
    expect(lesson.scene).toBe('apt');
    expect(lesson.goal).toBeTruthy();
    expect(lesson.steps.length).toBeGreaterThanOrEqual(5);
    expect(lesson.steps.length).toBeLessThanOrEqual(9);
    for (const st of lesson.steps) {
      expect(Object.keys(LABELS), st.title).toContain(st.label);
      expect(st.title && st.text, st.title).toBeTruthy();
      expect(!!st.guess, st.title).toBe(st.label === 'guess');
    }
    expect(lesson.steps.some((s) => s.label === 'mistake')).toBe(true);
    expect(lesson.steps.filter((s) => s.where?.length)).toHaveLength(1);
    const words = LONG.has(file) ? lesson.words : lesson.newWords;
    expect(words.length).toBeGreaterThanOrEqual(1);
    expect(words.length).toBeLessThanOrEqual(5);
    // Chapter 21 (English) is taught in English only: its long-format words are { en, meaning }
    for (const w of words) expect(LONG.has(file) ? (lesson.chapter === 21 || w.te) && w.en && w.meaning : w.word && w.means, JSON.stringify(w)).toBeTruthy();
    expect(lesson.keyPoints.length).toBeGreaterThanOrEqual(2);
    expect(lesson.keyPoints.length).toBeLessThanOrEqual(4);
    expect(lesson.recap.length).toBeGreaterThanOrEqual(2);
    expect(lesson.recap.length).toBeLessThanOrEqual(4);
  });

  it('every view is a known scene with good data; Guess answers are the scene\'s own values', () => {
    let prev = null;
    lesson.steps.forEach((st, k) => {
      const where = `step ${k + 1}`;
      const { frames, revealFrames } = stepViews(prev, st);
      for (const v of [...frames, ...revealFrames]) {
        expect(SCENES[v.kind], `${where}: scene ${v.kind}`).toBeTruthy();
        expect(SCENES[v.kind].check(v), where).toEqual([]);
        expect(sceneOf(v).tracker.length, `${where}: tracker`).toBeGreaterThan(0);
      }
      prev = [...frames, ...revealFrames].slice(-1)[0];
      if (st.guess) {
        const g = st.guess;
        expect(g.options.length, where).toBeGreaterThanOrEqual(2);
        expect(g.options.length, where).toBeLessThanOrEqual(4);
        expect(new Set(g.options).size, where).toBe(g.options.length);
        expect(Number.isInteger(g.answer) && g.answer >= 0 && g.answer < g.options.length, where).toBe(true);
        expect(g.question && g.right && g.wrong, where).toBeTruthy();
        expect(/^(right|not quite)/i.test(g.right) || /^(right|not quite)/i.test(g.wrong), where).toBe(false);
        expect(g.verify, `${where}: a Guess names the scene value it asks for`).toBeTruthy();
        const value = sceneOf(prev).values[g.verify];
        expect(value, `${where}: ${g.verify} on the last view`).not.toBeUndefined();
        g.options.forEach((o, i) => expect(matches(o, value), `${where}: option ${o} vs ${value}`).toBe(i === g.answer));
      }
    });
  });

  it('has a Shortcut vs long way panel, and every panel gives the same answer both ways', () => {
    const panels = lesson.steps.filter((s) => s.shortcut);
    expect(panels.length).toBeGreaterThan(0);
    for (const st of panels) {
      const sc = shortcutOf(st);
      expect(sc, st.shortcut.name).toBeTruthy();
      expect(typeof sc.answer === 'number' ? same(sc.answer, sc.check) : sc.answer === sc.check, `${st.title}: ${sc.answer} vs ${sc.check}`).toBe(true);
      expect(sc.shortSeconds).toBeLessThan(sc.longSeconds);
    }
  });

  it.skipIf(LONG.has(file))('Try it: about 45 s, the method gives the answer, wrong answers get their own feedback', () => {
    const tr = lesson.tryIt;
    expect(tr.question).toBeTruthy();
    expect(tr.seconds >= 30 && tr.seconds <= 90).toBe(true);
    const m = methodOf(tr.method);
    expect(m, 'Try it names a method for its working').toBeTruthy();
    expect(typeof m.answer === 'number' ? same(m.answer, m.check) : m.answer === m.check, 'shortcut and long way agree').toBe(true);
    if (tr.options) {
      expect(tr.options.length).toBeGreaterThanOrEqual(2);
      expect(matches(tr.options[tr.answer], typeof m.answer === 'number' && readNumber(tr.options[tr.answer]) !== null ? m.answer : m.text)).toBe(true);
      expect(judgeTry(tr, tr.answer).right).toBe(true);
      for (const w of tr.wrong) { expect(w.option).not.toBe(tr.answer); expect(judgeTry(tr, w.option).feedback).toBe(w.text); }
    } else {
      expect(same(tr.answer, m.answer), `${tr.answer} vs method ${m.answer}`).toBe(true);
      expect(judgeTry(tr, String(tr.answer)).right).toBe(true);
      for (const w of tr.wrong) { expect(same(w.value, tr.answer)).toBe(false); expect(judgeTry(tr, String(w.value)).feedback).toBe(w.text); }
    }
    expect(tr.wrong.length).toBeGreaterThan(0);
    expect(new Set(tr.wrong.map((w) => w.value ?? w.option)).size).toBe(tr.wrong.length);
    expect(tr.hint).toBeTruthy();
  });

  it.skipIf(LONG.has(file))('Practise: 3 distinct Placement aptitude questions that exist', () => {
    expect(lesson.practice).toHaveLength(3);
    expect(new Set(lesson.practice).size).toBe(3);
    for (const id of lesson.practice) expect(BANK.has(id), id).toBe(true);
  });

  it('has no links out and no emoji or arrows', () => {
    const text = JSON.stringify(lesson);
    expect(text).not.toMatch(/https?:|www\.|\.com\b/i);
    expect(text).not.toMatch(BANNED);
  });
});
