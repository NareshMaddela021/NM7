// Data analysis course: every piece of written course content keeps the format of content/courses/da/WRITING.md (the
// rules are lib/gecourse/check.js's, run against this course's order by ./check.js, plus this course's pandas rules;
// this runs them on every finished lesson: its course file with "finished": true, its step-through and its extras). A
// lesson not finished yet is a slot: its title and video come from order.json and nothing else is checked.
// scripts/da-steps.mjs --check keeps the frames.
import { describe, expect, it } from 'vitest';
import COURSE from '../../content/courses/da/course.json';
import ORDER from '../../content/dacourse/order.json';
import { courseFileProblems, extrasProblems, pandasProblems, stepsProblems, wordsProblems } from './check';
import { fillSteps } from '../../../scripts/da-steps.mjs';
import { CHAPTERS, courseTotals, lessonEntry, lessonName, lessonsInOrder } from './order';

const name = (p) => p.split('/').pop().replace(/\.json$/, '');
const byName = (glob) => Object.fromEntries(Object.entries(glob).map(([p, x]) => [name(p), x]));
const COURSE_FILES = byName(import.meta.glob('../../content/dacourse/lessons/*.json', { eager: true, import: 'default' }));
const STEPS = byName(import.meta.glob('../../content/courses/da/lessons/*.json', { eager: true, import: 'default' }));
const EXTRAS = byName(import.meta.glob('../../content/courses/da/extras/*.json', { eager: true, import: 'default' }));
const START = byName(import.meta.glob('../../content/dacourse/start/*.json', { eager: true, import: 'default' }));
const FINISHED = Object.entries(COURSE_FILES).filter(([, f]) => f.finished === true).map(([id]) => id);

// the lesson titles exactly as the video files name them
const TITLES = [
  ['pandas basics', ['DataFrames', 'Reading CSV and Excel files', 'Selecting rows and columns', 'Sorting and filtering']],
  ['Cleaning data', ['Missing values', 'Duplicates and data types', 'Text and dates']],
  ['Summarising', ['groupby', 'Pivot tables in pandas', 'Merging tables']],
  ['Charts', ['Line and bar charts', 'Histograms and box plots', 'Telling a story with charts']],
  ['Exploring a dataset', ['A first look at a dataset', 'Finding patterns', 'Writing up findings']],
  ['Real analyses', ['Sales analysis', 'Customer churn', 'Survey data']],
  ['Capstone', ['An end-to-end analysis project', 'Data analyst interview practice']],
];

describe('the course shape', () => {
  it('Start here 0.1 and 0.2, Chapters 1 to 7, 21 lessons: 23 video slots', () => {
    expect(ORDER.startHere.map((x) => [x.id, x.kind, x.display, x.title])).toEqual([['da-start-what', 'video', '0.1', 'What an analyst does with Python'], ['da-start-setup', 'video', '0.2', 'Notebooks and setup']]);
    expect(CHAPTERS.map((c) => c.n)).toEqual([1, 2, 3, 4, 5, 6, 7]);
    expect(lessonsInOrder()).toHaveLength(21);
    for (const c of CHAPTERS) c.lessons.forEach((l, k) => { expect(l.display).toBe(`${c.n}.${k + 1}`); expect(l.id).toBe(`da-${c.n}-${k + 1}`); });
    expect(CHAPTERS.every((c) => c.lang === 'python')).toBe(true);
    expect(ORDER.exam).toEqual({ passPercent: 85, tries: 3, waitHours: 24 });
    expect(lessonName('da-3-1')).toBe('3.1 groupby');
    expect(courseTotals()).toMatchObject({ lessons: 21, chapters: 7 });
  });

  it('chapter and lesson titles are exactly the video files\'', () => {
    expect(CHAPTERS.map((c) => [c.title, c.lessons.map((l) => l.title)])).toEqual(TITLES);
  });

  it('course.json lists the same chapters and lessons as order.json', () => {
    expect(COURSE.chapters.map((c) => [c.id, c.title, c.lessons.map((l) => [l.id, l.title])])).toEqual(CHAPTERS.map((c) => [c.id, c.title, c.lessons.map((l) => [l.id, l.title])]));
  });

  it('every file belongs to a lesson in order.json, and 3.1 (the sample) is finished', () => {
    for (const id of [...Object.keys(COURSE_FILES), ...Object.keys(STEPS), ...Object.keys(EXTRAS)]) expect(lessonEntry(id), id).not.toBeNull();
    expect(FINISHED).toContain('da-3-1');
  });

  it('Start here has its two pages, with the same titles as order.json', () => {
    expect(Object.keys(START).sort()).toEqual(['da-start-setup', 'da-start-what']);
    for (const s of ORDER.startHere) expect([START[s.id].id, START[s.id].title, START[s.id].kind]).toEqual([s.id, s.title, s.kind]);
  });
});

describe('the checker runs against this course\'s order and its pandas rules', () => {
  it('a lesson id of another course is refused', () => {
    expect(courseFileProblems({ lesson: 'ag-3-1' }, 'ag-3-1')).toEqual(['ag-3-1: not in order.json']);
    expect(stepsProblems({ id: 'da-3-1', course: 'ag' }, 'da-3-1').join('\n')).toContain('course: da');
  });
  it('a problem without pandas, without a CSV per test, or printing a dtype is refused', () => {
    const t = (out, csv = 'a\n1\n') => ({ in: '', out, files: { 'x.csv': csv } });
    const good = { id: 'q', packages: ['pandas'], files: { 'x.csv': 'a\n1\n' }, tests: [t('1'), t('2', 'a\n2\n')], solution: { python: 'import pandas as pd\n' } };
    expect(pandasProblems(good)).toEqual([]);
    expect(pandasProblems({ ...good, packages: undefined }).join()).toContain('packages');
    expect(pandasProblems({ ...good, tests: [t('1'), { in: '', out: '2' }] }).join()).toContain('its own CSV');
    expect(pandasProblems({ ...good, tests: [t('1'), t('Name: marks, dtype: int64', 'a\n3\n')] }).join()).toContain('dtype');
  });
});

describe.each(FINISHED)('finished lesson %s', (id) => {
  it('its course file: the intro card, 10 Python problems with pandas and 1 assignment', () => {
    expect(courseFileProblems(COURSE_FILES[id], id)).toEqual([]);
  });
  it('its step-through: 4 to 7 steps, one guess, one common mistake, the new words', () => {
    expect(STEPS[id], `${id}: content/courses/da/lessons/${id}.json`).toBeTruthy();
    expect(stepsProblems(STEPS[id], id)).toEqual([]);
    expect(wordsProblems(STEPS[id].words)).toEqual([]);
  });
  it('its extras: a cheat sheet and 5 MCQs', () => {
    expect(extrasProblems(EXTRAS[id], id)).toEqual([]);
  });
  it('the frames are what scripts/da-steps.mjs writes', () => {
    expect(STEPS[id]).toEqual(fillSteps(STEPS[id]));
  });
});
