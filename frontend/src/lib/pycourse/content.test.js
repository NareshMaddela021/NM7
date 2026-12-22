// Python course (PLAN PY): every piece of written course content keeps the format of content/courses/py/WRITING.md
// (the rules are in check.js and rule2.js; this runs them): Start here, and every finished lesson (its course file
// with "finished": true, its step-through and its extras), grand assignment and chapter quiz. A lesson not finished
// yet is a slot: its title and video come from order.json and nothing else is checked. solutions.test.js runs the code.
import { describe, expect, it } from 'vitest';
import COURSE from '../../content/courses/py/course.json';
import ORDER from '../../content/pycourse/order.json';
import { courseFileProblems, extrasProblems, grandProblems, stepsProblems, wordsProblems } from './check';
import { quickCheckProblems } from '../dsacourse/check';
import { CHAPTERS, lessonEntry, lessonsInOrder } from './order';
import { rule2Problems } from './rule2';

const name = (p) => p.split('/').pop().replace(/\.json$/, '');
const byName = (glob) => Object.fromEntries(Object.entries(glob).map(([p, x]) => [name(p), x]));
const COURSE_FILES = byName(import.meta.glob('../../content/pycourse/lessons/*.json', { eager: true, import: 'default' }));
const STEPS = byName(import.meta.glob('../../content/courses/py/lessons/*.json', { eager: true, import: 'default' }));
const EXTRAS = byName(import.meta.glob('../../content/courses/py/extras/*.json', { eager: true, import: 'default' }));
const GRAND = byName(import.meta.glob('../../content/pycourse/grand/*.json', { eager: true, import: 'default' }));
const START = byName(import.meta.glob('../../content/pycourse/start/*.json', { eager: true, import: 'default' }));
const QUIZZES = byName(import.meta.glob('../../content/courses/py/quizzes/*.json', { eager: true, import: 'default' }));
const FINISHED = Object.entries(COURSE_FILES).filter(([, f]) => f.finished === true).map(([id]) => id);

describe('the course shape', () => {
  it('Start here 0.1 and 0.2, Chapter 0 to 14, 76 lessons: 78 video slots', () => {
    expect(ORDER.startHere.map((x) => [x.id, x.kind, x.display || null])).toEqual([['py-start-what', 'video', '0.1'], ['py-start-how', 'video', '0.2'], ['py-start-check', 'quiz', null]]);
    expect(CHAPTERS.map((c) => c.n)).toEqual([...Array(15).keys()]);
    expect(lessonsInOrder()).toHaveLength(76);
    expect(CHAPTERS[0].lessons.map((l) => l.display)).toEqual(['0.3', '0.4', '0.5', '0.6', '0.7']);
    for (const c of CHAPTERS.slice(1)) c.lessons.forEach((l, k) => expect(l.display).toBe(`${c.n}.${k + 1}`));
    expect(ORDER.exam).toEqual({ passPercent: 85, tries: 3, waitHours: 24 });
  });

  it('course.json lists the same chapters and lessons as order.json', () => {
    expect(COURSE.chapters.map((c) => [c.id, c.lessons.map((l) => l.id)])).toEqual(CHAPTERS.map((c) => [c.id, c.lessons.map((l) => l.id)]));
  });

  it('every file belongs to a lesson in order.json', () => {
    for (const id of [...Object.keys(COURSE_FILES), ...Object.keys(STEPS), ...Object.keys(EXTRAS)]) expect(lessonEntry(id), id).not.toBeNull();
  });
});

describe('Start here', () => {
  it('What Python is: 4 to 8 points with the new words Telugu first', () => {
    const x = START['py-start-what'];
    expect(x.inThisVideo.length).toBeGreaterThanOrEqual(4);
    expect(x.inThisVideo.length).toBeLessThanOrEqual(8);
  });

  it('How to learn: "No coding before? Start with Chapter 0" and the six steps', () => {
    const x = START['py-start-how'];
    expect(x.sections[0].heading).toBe('No coding before? Start with Chapter 0');
    expect(JSON.stringify(x)).toMatch(/85/);
  });

  it('the quick check: Chapter 0 ideas only (no Python), one right answer each, a pass mark', () => {
    const x = START['py-start-check'];
    expect(quickCheckProblems(x)).toEqual([]);
    for (const it of x.quiz) expect(rule2Problems('py-0-6', 'quick check', { text: [it.q, ...it.options, it.explain].join('\n') })).toEqual([]);
  });
});

describe.each(FINISHED)('finished lesson %s', (id) => {
  it('its course file (intro, practice problems or exercises, assignment)', () => {
    expect(courseFileProblems(COURSE_FILES[id], id)).toEqual([]);
  });
  it('its step-through (4 to 7 steps, new words, one guess, the example programs)', () => {
    expect(STEPS[id], `content/courses/py/lessons/${id}.json`).toBeTruthy();
    expect(stepsProblems(STEPS[id], id)).toEqual([]);
  });
  it('its extras (one-page cheat sheet, 5 MCQs)', () => {
    expect(extrasProblems(EXTRAS[id], id)).toEqual([]);
  });
});

describe('finished chapters', () => {
  const done = CHAPTERS.filter((c) => c.lessons.every((l) => COURSE_FILES[l.id]?.finished === true));
  it.each(done.filter((c) => c.n > 0).map((c) => [c.n]))('chapter %i has its grand assignment', (n) => {
    const g = GRAND[`py-ch${n}`];
    expect(g?.finished, `content/pycourse/grand/py-ch${n}.json`).toBe(true);
    expect(grandProblems(g, n)).toEqual([]);
  });
  it.each(done.map((c) => [c.n]))('chapter %i has its chapter quiz (5 questions like every nm7 chapter quiz, nothing taught later)', (n) => {
    const qz = QUIZZES[`py-q${n}`];
    expect(qz, `content/courses/py/quizzes/py-q${n}.json`).toBeTruthy();
    expect(qz.questions).toHaveLength(5); // the server marks exactly 5 answers (catalog.QUIZ_QUESTIONS)
    for (const q of qz.questions) expect(q.answer, 'answers live on the server').toBeUndefined();
    const last = CHAPTERS[n].lessons.at(-1).id;
    // a line that looks like code (brackets, equals, a colon at the end, a #) is checked as code; plain words are not
    const codeLines = qz.questions.flatMap((q) => [q.q, ...q.options]).flatMap((s) => String(s).split('\n')).filter((l) => /[()=[\]#]|:\s*$/.test(l));
    expect(rule2Problems(last, `py-q${n}`, { code: codeLines.join('\n'), allow: n === 0 ? ['print'] : [] })).toEqual([]);
    expect(COURSE.chapters[n].quiz).toBe(`py-q${n}`);
  });
  it('no grand assignment for Chapter 0', () => {
    expect(GRAND['py-ch0']).toBeUndefined();
  });
});

describe('new words', () => {
  it.each(FINISHED)('%s explains its new words Telugu first', (id) => {
    expect(wordsProblems(STEPS[id]?.words)).toEqual([]);
  });
});
