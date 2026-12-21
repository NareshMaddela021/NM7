// DSA course (PLAN DSA-BEGINNER): every piece of written course content keeps the format of
// content/courses/dsa/WRITING.md (the rules are in check.js, neutral.js and rule2.js; this runs them):
//   - Start here: the video page, the reading page and the quick check;
//   - a finished lesson (content/dsacourse/lessons/<id>.json with "finished": true): its course file (intro card,
//     10 practice problems and the assignment), its steps (picture, animation, code, name; no code in the video
//     words) and its extras (cheat sheet, 5-question MCQ);
//   - a finished grand assignment (content/dsacourse/grand/dsa-ch<n>.json);
//   - when order.json says "complete": true (the last content PR), every lesson, grand assignment, chapter quiz and
//     the exam bank exist and are finished.
// A lesson not finished yet is a skeleton: its title and place come from order.json and it is not checked here.
// solutions.test.js runs the code (every solution passes its tests, every starter fails one).
import { describe, expect, it } from 'vitest';
import COURSE from '../../content/courses/dsa/course.json';
import ORDER from '../../content/dsacourse/order.json';
import { courseFileProblems, extrasProblems, grandProblems, quickCheckProblems, stepsProblems } from './check';
import { codeIn } from './neutral';
import { CHAPTERS, lessonEntry, lessonsInOrder } from './order';
import { rule2Problems } from './rule2';

const name = (p) => p.split('/').pop().replace(/\.json$/, '');
const byName = (glob) => Object.fromEntries(Object.entries(glob).map(([p, x]) => [name(p), x]));
const COURSE_FILES = byName(import.meta.glob('../../content/dsacourse/lessons/*.json', { eager: true, import: 'default' }));
const STEPS = byName(import.meta.glob('../../content/courses/dsa/lessons/*.json', { eager: true, import: 'default' }));
const EXTRAS = byName(import.meta.glob('../../content/courses/dsa/extras/*.json', { eager: true, import: 'default' }));
const GRAND = byName(import.meta.glob('../../content/dsacourse/grand/*.json', { eager: true, import: 'default' }));
const START = byName(import.meta.glob('../../content/dsacourse/start/*.json', { eager: true, import: 'default' }));
const QUIZZES = byName(import.meta.glob('../../content/courses/dsa/quizzes/*.json', { eager: true, import: 'default' }));
const BANK = Object.values(import.meta.glob('../../content/courses/dsa/exam.json', { eager: true, import: 'default' }))[0];

const FINISHED = Object.entries(COURSE_FILES).filter(([, f]) => f.finished === true).map(([id]) => id);
const words = (o) => JSON.stringify(o);

describe('Start here', () => {
  it('the video page: a placeholder and 4 to 8 plain points (no code: the video is language-neutral)', () => {
    const x = START['dsa-start-what'];
    expect(x.video).toBeNull();
    expect(x.placeholder.length).toBeGreaterThan(20);
    expect(x.inThisVideo.length).toBeGreaterThanOrEqual(4);
    expect(x.inThisVideo.length).toBeLessThanOrEqual(8);
    for (const p of x.inThisVideo) {
      expect(p.title.length).toBeGreaterThan(3);
      expect(p.text.length).toBeGreaterThan(20);
      expect(codeIn(p.title), p.title).toBe('');
      expect(codeIn(p.text), p.text).toBe('');
    }
  });

  it('How to learn: a video with its text under it (sections with a heading and paragraphs or bullets)', () => {
    const x = START['dsa-start-how'];
    expect(x.sections.length).toBeGreaterThanOrEqual(3);
    for (const s of x.sections) {
      expect(s.heading.length).toBeGreaterThan(3);
      expect((s.paragraphs || []).length + (s.bullets || []).length + (s.table ? 1 : 0)).toBeGreaterThan(0);
    }
  });

  it('the quick check: about 8 short Python questions, one right answer each, and a pass mark', () => {
    const x = START['dsa-start-check'];
    expect(quickCheckProblems(x)).toEqual([]);
    expect(x.intro.length).toBeGreaterThan(20);
  });

  it('has no links out of nm7', () => {
    for (const x of Object.values(START)) expect(words(x)).not.toMatch(/https?:|www\./);
  });
});

describe('the lesson 1.1 example is finished (it shows the content agents the whole format)', () => {
  it('is finished', () => expect(FINISHED).toContain('dsa-b1-1'));
});

describe.each(Object.keys(COURSE_FILES).map((id) => [id]))('course file %s', (id) => {
  it('belongs to a lesson of the course', () => {
    expect(lessonEntry(id), `${id} is not in order.json`).toBeTruthy();
    expect(COURSE_FILES[id].lesson).toBe(id);
    expect(typeof COURSE_FILES[id].finished).toBe('boolean');
  });
});

describe.each(FINISHED.map((id) => [id]))('finished lesson %s', (id) => {
  it('course file: intro card, 10 practice problems (4 Easy, 4 Medium, 2 Hard; 1 and 2 warm-ups) and the assignment', () => {
    expect(courseFileProblems(COURSE_FILES[id], id)).toEqual([]);
  });
  it('steps: picture, then animation, then code, then the name; no code in what the video shows', () => {
    expect(STEPS[id], `content/courses/dsa/lessons/${id}.json`).toBeTruthy();
    expect(stepsProblems(STEPS[id], id)).toEqual([]);
  });
  it('extras: the cheat sheet and the 5-question MCQ', () => {
    expect(extrasProblems(EXTRAS[id], id)).toEqual([]);
    expect(EXTRAS[id].lesson).toBe(id);
  });
  it('has no links out of nm7', () => {
    expect(words([COURSE_FILES[id], EXTRAS[id]])).not.toMatch(/https?:|www\./);
  });
});

describe.each(Object.keys(GRAND).map((id) => [id]))('grand assignment %s', (id) => {
  it('belongs to a chapter and, when finished, keeps the format', () => {
    const n = Number(id.replace('dsa-ch', ''));
    expect(CHAPTERS.some((c) => c.n === n), id).toBe(true);
    if (GRAND[id].finished) expect(grandProblems(GRAND[id], n)).toEqual([]);
  });
});

describe('the checks themselves', () => {
  it('refuse code in video words and allow plain maths', () => {
    expect(codeIn('Show the words Hello on the screen')).toBe('');
    expect(codeIn('5 + 3 = 8, and i < n')).toBe('');
    expect(codeIn('The work grows like O(n)')).toBe('');
    expect(codeIn('Call print("Hello")')).not.toBe('');
    expect(codeIn('if a == b')).not.toBe('');
    expect(codeIn('nums.append(4)')).not.toBe('');
    expect(codeIn('for i in range(n):')).not.toBe('');
  });
  it('catch a broken lesson (the 1.1 example with one thing wrong at a time)', () => {
    const f = COURSE_FILES['dsa-b1-1'];
    const broken = (change) => { const x = structuredClone(f); change(x); return courseFileProblems(x, 'dsa-b1-1'); };
    expect(broken((x) => { x.questions[4].level = 'Easy'; }).join()).toMatch(/level/);
    expect(broken((x) => { x.questions[0].starter.python = 'print("A")\nprint("B")\nprint("C")\n'; }).join()).toMatch(/warm-up/);
    expect(broken((x) => { delete x.questions[2].hints.outline; }).join()).toMatch(/hints/);
    expect(broken((x) => { x.questions.pop(); }).join()).toMatch(/assignment/);
    expect(broken((x) => { x.questions[3].solution.python = 'for k in range(3):\n    print("Mango")\n'; }).join()).toMatch(/for and range/);
    const steps = structuredClone(STEPS['dsa-b1-1']);
    steps.steps.reverse();
    expect(stepsProblems(steps, 'dsa-b1-1').join()).toMatch(/stages go/);
    const ex = structuredClone(EXTRAS['dsa-b1-1']);
    ex.quiz.pop();
    expect(extrasProblems(ex, 'dsa-b1-1').join()).toMatch(/5 questions/);
  });
  it('rule 2 refuses an idea before its lesson and allows it after', () => {
    expect(rule2Problems('dsa-b1-1', 'x', { code: 'd = {}\nprint(d)', lang: 'python' }).length).toBeGreaterThan(0);
    expect(rule2Problems('dsa-b5-1', 'x', { code: 'd = {}\nprint(d)', lang: 'python' })).toEqual([]);
    expect(rule2Problems('dsa-b1-1', 'x', { text: 'Later you will meet dictionaries.' })).toEqual([]);
  });
});

describe('the whole course (when order.json says complete)', () => {
  const pending = lessonsInOrder().filter((l) => !COURSE_FILES[l.id]?.finished).map((l) => l.id);
  it(ORDER.complete ? 'every part is written and finished' : `is being written (${lessonsInOrder().length - pending.length} of ${lessonsInOrder().length} lessons finished)`, () => {
    if (!ORDER.complete) {
      expect(ORDER.complete === undefined || ORDER.complete === false).toBe(true);
      return;
    }
    expect(pending, 'lessons not finished').toEqual([]);
    for (const ch of CHAPTERS) {
      expect(GRAND[ch.id]?.finished, `${ch.id} grand assignment`).toBe(true);
      const quiz = COURSE.chapters.find((c) => c.id === ch.id)?.quiz;
      expect(quiz, `${ch.id} chapter quiz`).toBe(`dsa-q${20 + ch.n}`);
      expect(QUIZZES[quiz], `${quiz}.json`).toBeTruthy();
    }
    expect(BANK, 'content/courses/dsa/exam.json').toBeTruthy();
  });
});
