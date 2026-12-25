// Statistics course: every piece of written course content keeps the format of content/courses/st/WRITING.md (the
// rules are lib/gecourse/check.js's, run against this course's order by ./check.js; this runs them on every finished
// lesson: its course file with "finished": true, its step-through and its extras). A lesson not finished yet is a slot:
// its title and video come from order.json and nothing else is checked. scripts/st-steps.mjs --check keeps the frames.
import { describe, expect, it } from 'vitest';
import COURSE from '../../content/courses/st/course.json';
import ORDER from '../../content/stcourse/order.json';
import { courseFileProblems, extrasProblems, stepsProblems, wordsProblems } from './check';
import { fillSteps } from '../../../scripts/st-steps.mjs';
import { CHAPTERS, courseTotals, lessonEntry, lessonName, lessonsInOrder } from './order';

const name = (p) => p.split('/').pop().replace(/\.json$/, '');
const byName = (glob) => Object.fromEntries(Object.entries(glob).map(([p, x]) => [name(p), x]));
const COURSE_FILES = byName(import.meta.glob('../../content/stcourse/lessons/*.json', { eager: true, import: 'default' }));
const STEPS = byName(import.meta.glob('../../content/courses/st/lessons/*.json', { eager: true, import: 'default' }));
const EXTRAS = byName(import.meta.glob('../../content/courses/st/extras/*.json', { eager: true, import: 'default' }));
const FINISHED = Object.entries(COURSE_FILES).filter(([, f]) => f.finished === true).map(([id]) => id);

// the lesson titles exactly as the video files name them
const TITLES = [
  ['Describing data', ['Mean, median and mode', 'Range and standard deviation', 'Percentiles and quartiles', 'Outliers']],
  ['Seeing data', ['Histograms', 'Box plots', 'Scatter plots']],
  ['Probability', ['Probability basics', 'Conditional probability', 'Expected value']],
  ['Distributions', ['The normal distribution', 'Z-scores', 'The binomial distribution']],
  ['Samples', ['Population and sample', 'Sampling bias', 'Confidence intervals']],
  ['Testing ideas', ['Hypothesis tests', 'p-values in plain words', 'Analysing an A/B test']],
  ['Relationships', ['Correlation', 'Correlation is not causation', 'Simple linear regression']],
  ['Capstone', ['Statistics interview practice']],
];

describe('the course shape', () => {
  it('Start here 0.1 and 0.2, Chapters 1 to 8, 23 lessons: 25 video slots', () => {
    expect(ORDER.startHere.map((x) => [x.id, x.kind, x.display, x.title])).toEqual([['st-start-why', 'video', '0.1', 'Why analysts need statistics'], ['st-start-kinds', 'video', '0.2', 'Numbers and categories']]);
    expect(CHAPTERS.map((c) => c.n)).toEqual([1, 2, 3, 4, 5, 6, 7, 8]);
    expect(lessonsInOrder()).toHaveLength(23);
    for (const c of CHAPTERS) c.lessons.forEach((l, k) => { expect(l.display).toBe(`${c.n}.${k + 1}`); expect(l.id).toBe(`st-${c.n}-${k + 1}`); });
    expect(CHAPTERS.every((c) => c.lang === 'python')).toBe(true);
    expect(ORDER.exam).toEqual({ passPercent: 85, tries: 3, waitHours: 24 });
    expect(lessonName('st-1-1')).toBe('1.1 Mean, median and mode');
    expect(courseTotals()).toMatchObject({ lessons: 23, chapters: 8 });
  });

  it('chapter and lesson titles are exactly the video files\'', () => {
    expect(CHAPTERS.map((c) => [c.title, c.lessons.map((l) => l.title)])).toEqual(TITLES);
  });

  it('course.json lists the same chapters and lessons as order.json', () => {
    expect(COURSE.chapters.map((c) => [c.id, c.title, c.lessons.map((l) => [l.id, l.title])])).toEqual(CHAPTERS.map((c) => [c.id, c.title, c.lessons.map((l) => [l.id, l.title])]));
  });

  it('every file belongs to a lesson in order.json, and 1.1 (the sample) is finished', () => {
    for (const id of [...Object.keys(COURSE_FILES), ...Object.keys(STEPS), ...Object.keys(EXTRAS)]) expect(lessonEntry(id), id).not.toBeNull();
    expect(FINISHED).toContain('st-1-1');
  });
});

describe('the checker runs against this course\'s order', () => {
  it('a lesson id of another course is refused', () => {
    expect(courseFileProblems({ lesson: 'ge-7-2' }, 'ge-7-2')).toEqual(['ge-7-2: not in order.json']);
    expect(stepsProblems({ id: 'st-1-1', course: 'ge' }, 'st-1-1').join('\n')).toContain('course: st');
  });
});

describe.each(FINISHED)('finished lesson %s', (id) => {
  it('its course file: the intro card, 10 Python problems and 1 assignment', () => {
    expect(courseFileProblems(COURSE_FILES[id], id)).toEqual([]);
  });
  it('its step-through: 4 to 7 steps, one guess, one common mistake, the new words', () => {
    expect(STEPS[id], `${id}: content/courses/st/lessons/${id}.json`).toBeTruthy();
    expect(stepsProblems(STEPS[id], id)).toEqual([]);
    expect(wordsProblems(STEPS[id].words)).toEqual([]);
  });
  it('its extras: a cheat sheet and 5 MCQs', () => {
    expect(extrasProblems(EXTRAS[id], id)).toEqual([]);
  });
  it('the frames are what scripts/st-steps.mjs writes', () => {
    expect(STEPS[id]).toEqual(fillSteps(STEPS[id]));
  });
});
