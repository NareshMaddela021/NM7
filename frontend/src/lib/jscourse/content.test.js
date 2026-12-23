// JavaScript course: every piece of written course content keeps the format of content/courses/js/WRITING.md (the
// rules are in check.js and rule2.js; this runs them), the twin of lib/pycourse/content.test.js: Start here, and every
// finished lesson (its course file with "finished": true, its step-through and its extras), grand assignment and
// chapter quiz. A lesson not finished yet is a slot: its title and video come from order.json and nothing else is
// checked. solutions.test.js runs the code.
import { describe, expect, it } from 'vitest';
import COURSE from '../../content/courses/js/course.json';
import ORDER from '../../content/jscourse/order.json';
import { courseFileProblems, extrasProblems, grandProblems, problemProblems, readsInput, stepsProblems, wordsProblems } from './check';
import { quickCheckProblems } from '../dsacourse/check';
import { CHAPTERS, lessonEntry, lessonsInOrder } from './order';
import { rule2Problems } from './rule2';

const name = (p) => p.split('/').pop().replace(/\.json$/, '');
const byName = (glob) => Object.fromEntries(Object.entries(glob).map(([p, x]) => [name(p), x]));
const COURSE_FILES = byName(import.meta.glob('../../content/jscourse/lessons/*.json', { eager: true, import: 'default' }));
const STEPS = byName(import.meta.glob('../../content/courses/js/lessons/*.json', { eager: true, import: 'default' }));
const EXTRAS = byName(import.meta.glob('../../content/courses/js/extras/*.json', { eager: true, import: 'default' }));
const GRAND = byName(import.meta.glob('../../content/jscourse/grand/*.json', { eager: true, import: 'default' }));
const START = byName(import.meta.glob('../../content/jscourse/start/*.json', { eager: true, import: 'default' }));
const QUIZZES = byName(import.meta.glob('../../content/courses/js/quizzes/*.json', { eager: true, import: 'default' }));
const FINISHED = Object.entries(COURSE_FILES).filter(([, f]) => f.finished === true).map(([id]) => id);
const DONE = CHAPTERS.filter((c) => c.lessons.every((l) => COURSE_FILES[l.id]?.finished === true));

describe('the course shape', () => {
  it('Start here 0.1 and 0.2, Chapter 0 to 14, 75 lessons: 77 video slots', () => {
    expect(ORDER.course).toBe('js');
    expect(ORDER.startHere.map((x) => [x.id, x.kind, x.display || null])).toEqual([['js-start-what', 'video', '0.1'], ['js-start-how', 'video', '0.2'], ['js-start-check', 'quiz', null]]);
    expect(CHAPTERS.map((c) => c.n)).toEqual([...Array(15).keys()]);
    expect(CHAPTERS.every((c) => c.id === `js-ch${c.n}` && c.lang === 'javascript')).toBe(true);
    expect(lessonsInOrder()).toHaveLength(75);
    expect(CHAPTERS[0].lessons.map((l) => l.display)).toEqual(['0.3', '0.4', '0.5', '0.6', '0.7']);
    for (const c of CHAPTERS.slice(1)) c.lessons.forEach((l, k) => { expect(l.display).toBe(`${c.n}.${k + 1}`); expect(l.id).toBe(`js-${c.n}-${k + 1}`); });
    expect(ORDER.exam).toEqual({ passPercent: 85, tries: 3, waitHours: 24 });
  });

  it('course.json lists the same chapters and lessons as order.json, and a quiz only for a written chapter', () => {
    expect(COURSE.chapters.map((c) => [c.id, c.lessons.map((l) => l.id)])).toEqual(CHAPTERS.map((c) => [c.id, c.lessons.map((l) => l.id)]));
    expect(COURSE.chapters.map((c) => [c.id, c.lessons.map((l) => l.title)])).toEqual(CHAPTERS.map((c) => [c.id, c.lessons.map((l) => l.title)]));
    for (const c of COURSE.chapters) if (c.quiz) expect(QUIZZES[c.quiz], c.quiz).toBeTruthy();
  });

  it('every file belongs to a lesson in order.json', () => {
    for (const id of [...Object.keys(COURSE_FILES), ...Object.keys(STEPS), ...Object.keys(EXTRAS)]) expect(lessonEntry(id), id).not.toBeNull();
  });
});

describe('Start here', () => {
  it('What JavaScript is: 4 to 8 points', () => {
    const x = START['js-start-what'];
    expect(x.inThisVideo.length).toBeGreaterThanOrEqual(4);
    expect(x.inThisVideo.length).toBeLessThanOrEqual(8);
  });

  it('How to learn: "No coding before? Start with Chapter 0" and the six steps', () => {
    const x = START['js-start-how'];
    expect(x.sections[0].heading).toBe('No coding before? Start with Chapter 0');
    expect(JSON.stringify(x)).toMatch(/85/);
    expect(JSON.stringify(x)).not.toMatch(/Python/);
  });

  it('the quick check: Chapter 0 ideas, one right answer each, a pass mark', () => {
    const x = START['js-start-check'];
    expect(quickCheckProblems(x)).toEqual([]);
    for (const it of x.quiz) expect(rule2Problems('js-0-6', 'quick check', { text: [it.q, ...it.options, it.explain].join('\n') })).toEqual([]);
  });
});

describe('the checker', () => {
  // a written problem in the shape WRITING.md asks for (2.4 Getting input)
  const good = {
    id: 'js-2-4-q1', display: '2.4.1', kind: 'practice', level: 'Easy', title: 'Say hello', type: 'program',
    prompt: 'Read a name and print Hello, then the name.',
    tests: [{ in: 'Asha\n', out: 'Hello Asha' }, { in: 'Ravi\n', out: 'Hello Ravi' }, { in: 'Sita\n', out: 'Hello Sita' }, { in: 'A\n', out: 'Hello A' }, { in: 'Mohan Rao\n', out: 'Hello Mohan Rao' }],
    examples: [{ test: 0, why: 'The name read is Asha.' }, { test: 1, why: 'Any name works the same.' }, { test: 2, why: 'One more name.' }],
    hints: { idea: 'Read the name first.', approach: 'Keep it in a const.', outline: 'Read, then print.' },
    tutorial: { steps: ['Read the name with prompt.', 'Print Hello and the name.'], why: 'One read and one print: O(1) time and O(1) memory.' },
    solution: { javascript: 'const name = prompt();\nconsole.log("Hello " + name);\n' },
    starter: { javascript: '// Read a name, then print Hello and the name\n' },
  };
  it('passes a problem in the right shape', () => {
    expect(problemProblems(good, { lessonId: 'js-2-4', chapter: 2, k: 1, kind: 'practice' })).toEqual([]);
    expect(readsInput(good.solution.javascript)).toBe(true);
  });
  it('finds what is wrong', () => {
    const bad = { ...good, solution: { python: 'print(1)', javascript: good.solution.javascript }, level: 'Hard' };
    expect(problemProblems(bad, { lessonId: 'js-2-4', chapter: 2, k: 1, kind: 'practice' })).toEqual(['js-2-4-q1: level: problem 1 is Easy', 'js-2-4-q1: solution: JavaScript only']);
    expect(problemProblems(good, { lessonId: 'js-2-3', chapter: 2, k: 1, kind: 'practice' })).toEqual(['js-2-4-q1 solution: uses prompt() before 2.4 Getting input']);
    const fn = { ...good, type: 'function', fn: 'add_two', params: [{ name: 'a', type: 'int' }], returns: 'int', tests: [[[1], 2]] };
    expect(problemProblems(fn, { lessonId: 'js-2-4', chapter: 2, k: 1, kind: 'practice' })).toEqual(expect.arrayContaining(['js-2-4-q1: type: functions return values from 8.2; before that a problem is a whole program', 'js-2-4-q1: fn: the function name in camelCase']));
  });
});

describe.skipIf(!FINISHED.length).each(FINISHED.length ? FINISHED : ['none'])('finished lesson %s', (id) => {
  it('its course file (intro, practice problems or exercises, assignment)', () => {
    expect(courseFileProblems(COURSE_FILES[id], id)).toEqual([]);
  });
  it('its step-through (4 to 7 steps, new words, one guess, the example programs)', () => {
    expect(STEPS[id], `content/courses/js/lessons/${id}.json`).toBeTruthy();
    expect(stepsProblems(STEPS[id], id)).toEqual([]);
    expect(wordsProblems(STEPS[id]?.words)).toEqual([]);
  });
  it('its extras (one-page cheat sheet, 5 MCQs)', () => {
    expect(extrasProblems(EXTRAS[id], id)).toEqual([]);
  });
});

describe('finished chapters', () => {
  const grands = DONE.filter((c) => c.n > 0).map((c) => [c.n]);
  it.skipIf(!grands.length).each(grands.length ? grands : [[1]])('chapter %i has its grand assignment', (n) => {
    const g = GRAND[`js-ch${n}`];
    expect(g?.finished, `content/jscourse/grand/js-ch${n}.json`).toBe(true);
    expect(grandProblems(g, n)).toEqual([]);
  });
  const quizzes = DONE.map((c) => [c.n]);
  it.skipIf(!quizzes.length).each(quizzes.length ? quizzes : [[0]])('chapter %i has its chapter quiz (5 questions, nothing taught later)', (n) => {
    const qz = QUIZZES[`js-q${n}`];
    expect(qz, `content/courses/js/quizzes/js-q${n}.json`).toBeTruthy();
    expect(qz.questions).toHaveLength(5); // the server marks exactly 5 answers (catalog.QUIZ_QUESTIONS)
    for (const q of qz.questions) expect(q.answer, 'answers live on the server').toBeUndefined();
    const last = CHAPTERS[n].lessons.at(-1).id;
    // a line that looks like code (brackets, braces, equals, a semicolon) is checked as code; plain words are not
    const codeLines = qz.questions.flatMap((q) => [q.q, ...q.options]).flatMap((s) => String(s).split('\n')).filter((l) => /[()=[\]{};]/.test(l));
    expect(rule2Problems(last, `js-q${n}`, { code: codeLines.join('\n'), allow: n === 0 ? ['log'] : [] })).toEqual([]);
    expect(COURSE.chapters[n].quiz).toBe(`js-q${n}`);
  });
  it('no grand assignment for Chapter 0', () => {
    expect(GRAND['js-ch0']).toBeUndefined();
  });
});
