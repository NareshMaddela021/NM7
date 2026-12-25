// Power BI course: every piece of written course content keeps the format of content/courses/pb/WRITING.md (the rules
// are in check.js; this runs them on every finished lesson: its course file with "finished": true, its step-through
// and its extras). A lesson not finished yet is a slot: its title and video come from order.json and nothing else is
// checked. scripts/pe-steps.mjs --course pb --check keeps the token counts and frames. The sample dataset the lessons'
// numbers come from is in public/downloads/pb/ (four CSV files, a star schema).
import { existsSync, readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import COURSE from '../../content/courses/pb/course.json';
import ORDER from '../../content/pbcourse/order.json';
import START_WHAT from '../../content/pbcourse/start/pb-start-what.json';
import START_INSTALL from '../../content/pbcourse/start/pb-start-install.json';
import { courseFileProblems, earlyIdeas, extrasProblems, stepsProblems, wordsProblems, GENERIC } from './check';
import { PB_DOWNLOADS } from './downloads';
import { fillPbSteps, fillProblems } from '../../../scripts/pe-steps.mjs';
import { CHAPTERS, lessonEntry, lessonsInOrder } from './order';
import { scorePrompt } from '../promptChallenges/scoring';

const name = (p) => p.split('/').pop().replace(/\.json$/, '');
const byName = (glob) => Object.fromEntries(Object.entries(glob).map(([p, x]) => [name(p), x]));
const COURSE_FILES = byName(import.meta.glob('../../content/pbcourse/lessons/*.json', { eager: true, import: 'default' }));
const STEPS = byName(import.meta.glob('../../content/courses/pb/lessons/*.json', { eager: true, import: 'default' }));
const EXTRAS = byName(import.meta.glob('../../content/courses/pb/extras/*.json', { eager: true, import: 'default' }));
const FINISHED = Object.entries(COURSE_FILES).filter(([, f]) => f.finished === true).map(([id]) => id);
const PUBLIC = (href) => fileURLToPath(new URL(`../../../public${href}`, import.meta.url));

// the titles of the video files, exactly
const TITLES = [
  ['Getting data', ['Loading Excel and CSV', 'Cleaning with Power Query', 'Combining tables']],
  ['The data model', ['Fact and dimension tables', 'Relationships', 'The star schema']],
  ['DAX', ['Measures and columns', 'SUM, COUNT and AVERAGE', 'CALCULATE and filters', 'Time intelligence']],
  ['Visuals', ['Cards, bars and lines', 'Slicers and filters', 'Maps and tables']],
  ['Dashboards', ['Designing a dashboard', 'Drill-down and tooltips', 'Publishing and sharing']],
  ['Capstone', ['A sales dashboard project', 'Power BI interview practice']],
];

describe('the course shape', () => {
  it('Start here 0.1 and 0.2, Chapters 1 to 6, 18 lessons: 20 video slots', () => {
    expect(ORDER.course).toBe('pb');
    expect(ORDER.startHere.map((x) => [x.id, x.kind, x.display, x.title])).toEqual([
      ['pb-start-what', 'video', '0.1', 'What Power BI is'],
      ['pb-start-install', 'video', '0.2', 'Install and first report'],
    ]);
    expect(CHAPTERS.map((c) => c.n)).toEqual([1, 2, 3, 4, 5, 6]);
    expect(CHAPTERS.map((c) => c.lessons.length)).toEqual([3, 3, 4, 3, 3, 2]);
    expect(lessonsInOrder()).toHaveLength(18);
    for (const c of CHAPTERS) {
      expect(c.id).toBe(`pb-ch${c.n}`);
      expect(c.lang).toBe('prompt');
      c.lessons.forEach((l, k) => { expect(l.display).toBe(`${c.n}.${k + 1}`); expect(l.id).toBe(`pb-${c.n}-${k + 1}`); });
    }
    expect(ORDER.exam).toEqual({ passPercent: 85, tries: 3, waitHours: 24 });
  });

  it('chapter and lesson titles are exactly the video files\' titles', () => {
    expect(CHAPTERS.map((c) => [c.title, c.lessons.map((l) => l.title)])).toEqual(TITLES);
  });

  it('course.json lists the same chapters and lessons as order.json', () => {
    expect(COURSE.chapters.map((c) => [c.id, c.title, c.lessons.map((l) => [l.id, l.title])])).toEqual(CHAPTERS.map((c) => [c.id, c.title, c.lessons.map((l) => [l.id, l.title])]));
  });

  it('every file belongs to a lesson in order.json', () => {
    for (const id of [...Object.keys(COURSE_FILES), ...Object.keys(STEPS), ...Object.keys(EXTRAS)]) expect(lessonEntry(id), id).not.toBeNull();
  });

  it('an idea used before its lesson is caught (CALCULATE before 3.3, time intelligence before 3.4, a slicer before 4.2)', () => {
    expect(earlyIdeas('pb-3-2', 'X = CALCULATE([Total Sales], Stores[City] = "Guntur")')).toEqual(['CALCULATE (taught in 3.3)']);
    expect(earlyIdeas('pb-3-3', 'X = CALCULATE([Total Sales], Stores[City] = "Guntur")')).toEqual([]);
    expect(earlyIdeas('pb-3-3', 'YTD = TOTALYTD([Total Sales], Dates[Date])')).toEqual(['time intelligence (taught in 3.4)']);
    expect(earlyIdeas('pb-3-3', 'Pick the month in the slicer.')).toEqual(['a slicer (taught in 4.2)']);
  });

  it('the sample dataset: four CSV files of a star schema, linked from Start here 0.2', () => {
    const want = { Sales: 'SaleID,Date,StoreID,ProductID,Channel,Quantity,Amount', Products: 'ProductID,Product,Category,UnitPrice', Stores: 'StoreID,Store,City,State', Dates: 'Date,Year,MonthNo,Month,Quarter,Weekday,DayType' };
    expect(PB_DOWNLOADS.map((d) => d.href)).toEqual(Object.keys(want).map((t) => `/downloads/pb/${t}.csv`));
    for (const [t, head] of Object.entries(want)) {
      const p = PUBLIC(`/downloads/pb/${t}.csv`);
      expect(existsSync(p), p).toBe(true);
      expect(readFileSync(p, 'utf8').split('\n')[0]).toBe(head);
    }
    const sales = readFileSync(PUBLIC('/downloads/pb/Sales.csv'), 'utf8').trim().split('\n').slice(1);
    expect(sales).toHaveLength(720);
    const linked = START_INSTALL.sections.flatMap((s) => s.downloads || []).map((d) => d.href);
    expect(linked).toEqual(PB_DOWNLOADS.map((d) => d.href));
    expect(START_WHAT.inThisVideo.length).toBeGreaterThanOrEqual(4);
  });
});

describe.each(FINISHED)('finished lesson %s', (id) => {
  it('its course file: the intro card, 10 practice tasks and 1 assignment', () => {
    expect(courseFileProblems(COURSE_FILES[id], id)).toEqual([]);
  });
  it('its step-through: 4 to 7 steps, one guess, one common mistake, the new words', () => {
    expect(STEPS[id], `${id}: content/courses/pb/lessons/${id}.json`).toBeTruthy();
    expect(stepsProblems(STEPS[id], id)).toEqual([]);
    expect(wordsProblems(STEPS[id].words)).toEqual([]);
  });
  it('its extras: a cheat sheet and 5 MCQs', () => {
    expect(extrasProblems(EXTRAS[id], id)).toEqual([]);
  });
  it('the token counts and frames are what scripts/pe-steps.mjs --course pb writes', () => {
    expect(COURSE_FILES[id]).toEqual(fillProblems(COURSE_FILES[id]));
    expect(STEPS[id]).toEqual(fillPbSteps(STEPS[id]));
  });
  it('no cheat sheet example passes a task of the same lesson (the cheat sheet never gives an answer away)', () => {
    const qs = COURSE_FILES[id].questions;
    for (const ex of EXTRAS[id].cheatSheet.syntax) for (const q of qs) {
      expect(scorePrompt(q, ex.code, q.refTokens).score, `${q.id} is answered by the cheat sheet example "${ex.code.slice(0, 40)}..."`).toBeLessThan(90);
    }
  });
  it('every model answer scores 100; a generic answer scores 0 and the starter fails', () => {
    for (const q of COURSE_FILES[id].questions) {
      expect(scorePrompt(q, q.reference, q.refTokens).score, q.id).toBe(100);
      expect(scorePrompt(q, GENERIC, 12).score, q.id).toBe(0);
      if (q.starter) expect(scorePrompt(q, q.starter, q.refTokens).score, q.id).toBeLessThan(90);
    }
  });
});
