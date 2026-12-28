// Excel course: the course shape (Start here, 18 chapters, 71 lessons, titles exactly as the video files) and every
// finished lesson's written content (its course file with "finished": true, its upgraded step-through and its extras)
// keep the rules in check.js. A lesson not finished yet is a slot: the 48 other lessons of the first Excel course keep
// their old files (checked by lib/excel/excelLessons.test.js) and the 22 new ones show "Coming soon".
import { describe, expect, it } from 'vitest';
import COURSE from '../../content/courses/excel/course.json';
import ORDER from '../../content/excelcourse/order.json';
import START_WHY from '../../content/excelcourse/start/excel-start-why.json';
import START_SCREEN from '../../content/excelcourse/start/excel-start-screen.json';
import { courseFileProblems, earlyFunctions, extrasProblems, stepsProblems, wordsProblems } from './check';
import { CHAPTERS, START_HERE, courseTotals, lessonEntry, lessonsInOrder } from './order';

const name = (p) => p.split('/').pop().replace(/\.json$/, '');
const byName = (glob) => Object.fromEntries(Object.entries(glob).map(([p, x]) => [name(p), x]));
const COURSE_FILES = byName(import.meta.glob('../../content/excelcourse/lessons/*.json', { eager: true, import: 'default' }));
const STEPS = byName(import.meta.glob('../../content/courses/excel/lessons/*.json', { eager: true, import: 'default' }));
const EXTRAS = byName(import.meta.glob('../../content/courses/excel/extras/*.json', { eager: true, import: 'default' }));
const FINISHED = Object.entries(COURSE_FILES).filter(([, f]) => f.finished === true).map(([id]) => id);

// the titles of the 73 video files, exactly ("<number> <title>.mp4")
const VIDEOS = `0.1 Why Excel matters for every job|0.2 The Excel screen in 5 minutes|1.1 Cells and addresses|1.2 Text, numbers and dates|1.3 Formatting|1.4 Sort and filter|1.5 Freeze panes|2.1 Your first formula|2.2 Relative references and the fill handle|2.3 Absolute references - lock a cell with $|2.4 Mixed references|2.5 Order of operations|3.1 SUM, AVERAGE, MIN, MAX, COUNT|3.2 COUNTA and COUNTBLANK|3.3 ROUND|3.4 IF|3.5 AND and OR|3.6 Nested IF and IFS|4.1 LEFT, RIGHT, MID, LEN|4.2 TRIM, UPPER, PROPER|4.3 Joining text|4.4 FIND and SUBSTITUTE|5.1 Dates are numbers|5.2 TODAY, DATEDIF, EOMONTH|5.3 WEEKDAY and TEXT|6.1 VLOOKUP|6.2 Why VLOOKUP breaks|6.3 INDEX and MATCH|6.4 XLOOKUP|6.5 IFERROR|7.1 COUNTIF and SUMIF|7.2 COUNTIFS, SUMIFS, AVERAGEIFS|7.3 Conditional formatting|7.4 Drop-down lists|8.1 Duplicates|8.2 Blanks and errors|8.3 Splitting and joining columns|8.4 Consistent formats|9.1 What a pivot does|9.2 Rows, columns and values|9.3 Filters and slicers|9.4 Percent of total|9.5 Grouping dates|10.1 Choosing a chart|10.2 Column, line and pie|10.3 Combo charts and sparklines|10.4 A one-page dashboard|11.1 FILTER, SORT, UNIQUE|11.2 Goal Seek and what-if|11.3 Excel vs SQL|11.4 Interview tasks walkthrough|12.1 Excel Tables (Ctrl+T)|12.2 Structured references|12.3 Named ranges|13.1 Import and clean with Power Query|13.2 Append and merge queries|13.3 A report that refreshes itself|14.1 LET|14.2 LAMBDA|14.3 SEQUENCE, TEXTSPLIT and XMATCH|14.4 RANK, MEDIAN and PERCENTILE|15.1 Scenario Manager|15.2 Data tables|15.3 Solver|15.4 Forecast sheets|16.1 Percent change and growth|16.2 PMT and loans|16.3 NPV and IRR|17.1 Recording a macro|17.2 Reading simple VBA|17.3 Protecting and sharing workbooks|18.1 A sales report, start to finish|18.2 Excel shortcuts that save hours`.split('|');
const CHAPTER_NAMES = ['Spreadsheet basics', 'Formulas and references', 'Core functions', 'Text functions', 'Dates', 'Lookups',
  'Counting and adding with conditions', 'Cleaning data', 'Pivot tables', 'Charts and dashboards', 'Analyst toolkit and interviews',
  'Tables and names', 'Power Query', 'Advanced formulas', 'What-if and forecasting', 'Business maths', 'Automation and sharing', 'Capstone'];

describe('the course shape', () => {
  it('Start here 0.1 and 0.2, then Chapters 1 to 18 with 71 lessons: 73 video slots named exactly like the videos', () => {
    expect(ORDER.course).toBe('excel');
    expect(START_HERE.map((x) => [x.id, x.kind])).toEqual([['excel-start-why', 'video'], ['excel-start-screen', 'video']]);
    const shownNames = [...START_HERE, ...lessonsInOrder()].map((x) => `${x.display} ${x.title}`);
    expect(shownNames).toEqual(VIDEOS);
    expect(CHAPTERS.map((c) => c.n)).toEqual(Array.from({ length: 18 }, (_, k) => k + 1));
    expect(CHAPTERS.map((c) => c.title)).toEqual(CHAPTER_NAMES);
    for (const c of CHAPTERS) {
      expect(c.id).toBe(`excel-ch${c.n}`);
      expect(c.lang).toBe('excel');
      c.lessons.forEach((l, k) => { expect(l.display).toBe(`${c.n}.${k + 1}`); expect(l.id).toBe(`excel-${c.n}-${k + 1}`); });
    }
    expect(courseTotals().lessons).toBe(71);
    expect(ORDER.exam).toEqual({ passPercent: 85, tries: 3, waitHours: 24 });
  });

  it('the 49 lessons of the first course keep their ids and chapters; course.json lists the same as order.json', () => {
    expect(COURSE.chapters.map((c) => [c.id, c.title, c.lessons.map((l) => [l.id, l.title])])).toEqual(CHAPTERS.map((c) => [c.id, c.title, c.lessons.map((l) => [l.id, l.title])]));
    const old = Object.keys(STEPS);
    const OLD_49 = CHAPTERS.filter((c) => c.n <= 11).flatMap((c) => c.lessons.map((l) => l.id));
    expect(OLD_49).toHaveLength(49);
    for (const id of OLD_49) expect(old, id).toContain(id); // every old lesson keeps its step-through
    for (const id of old) expect(lessonEntry(id), id).not.toBeNull();
    // a new lesson (chapters 12 to 18) has a step-through only once it is finished
    for (const id of old.filter((x) => !OLD_49.includes(x))) expect(FINISHED, id).toContain(id);
    // chapters 1 to 11 keep their quizzes; chapters 12 to 14 have theirs (excel-q12 to excel-q14), 15 to 18 none yet
    expect(COURSE.chapters.map((c) => c.quiz)).toEqual([...Array.from({ length: 14 }, (_, k) => `excel-q${k + 1}`), ...Array(4).fill(null)]);
  });

  it('every file belongs to a lesson in order.json', () => {
    for (const id of [...Object.keys(COURSE_FILES), ...Object.keys(EXTRAS)]) expect(lessonEntry(id), id).not.toBeNull();
  });

  it('Start here: what the video says, and the screen and the 6 steps', () => {
    expect(START_WHY.inThisVideo.length).toBeGreaterThanOrEqual(4);
    expect(START_SCREEN.sections.some((s) => /6 steps/.test(s.heading))).toBe(true);
    expect(JSON.stringify([START_WHY, START_SCREEN])).not.toMatch(/https?:|www\.|\.com\b/i);
  });

  it('a function used before its lesson is caught (IFERROR before 6.5, COUNTIF before 7.1, FILTER before 11.1)', () => {
    expect(earlyFunctions('excel-6-4', '=IFERROR(XLOOKUP(A2,B:B,C:C),0)')).toEqual(['IFERROR (taught in 6.5)']);
    expect(earlyFunctions('excel-6-4', '=COUNTIF(A2:A9,"x")')).toEqual(['COUNTIF (taught in 7.1)']);
    expect(earlyFunctions('excel-6-4', '=FILTER(A2:A9,B2:B9>1)')).toEqual(['FILTER (taught in 11.1)']);
    expect(earlyFunctions('excel-6-4', '=IF(XLOOKUP(TRIM(A2),B2:B9,C2:C9,0)=0,"x",ROUND(C2,0))')).toEqual([]);
    expect(earlyFunctions('excel-6-3', '=XLOOKUP(A2,B2:B9,C2:C9)')).toEqual(['XLOOKUP (taught in 6.4)']);
    expect(earlyFunctions('excel-6-4', '=ABS(A2)')).toEqual(['ABS (not taught in this course)']);
    expect(earlyFunctions('excel-13-1', '=LET(x,A2,x*2)')).toEqual(['LET (taught in 14.1)']);
    expect(earlyFunctions('excel-16-2', '=NPV(5%,B2:B6)')).toEqual(['NPV (taught in 16.3)']);
    expect(earlyFunctions('excel-14-1', '=GST(B2)')).toEqual(['GST (not taught in this course)']);
    expect(earlyFunctions('excel-14-1', '=GST(B2)', ['GST'])).toEqual([]); // a name the task's sheet defines
    expect(earlyFunctions('excel-14-2', '=GST(B2)')).toEqual([]); // from 14.2: a LAMBDA of your own
  });

  it('the new words are Telugu first, then the English term', () => {
    expect(wordsProblems([{ te: 'lookup value', en: 'lookup value', meaning: 'x' }])).not.toEqual([]);
    expect(wordsProblems([{ te: 'వెతికే విలువ', en: 'lookup value', meaning: 'What you want to find.' }])).toEqual([]);
  });

  it('the sample lesson 6.4 and the two templates (13.1 and 14.1) are finished, each with all three files', () => {
    expect(FINISHED).toEqual(expect.arrayContaining(['excel-6-4', 'excel-13-1', 'excel-14-1']));
    for (const id of FINISHED) { expect(STEPS[id], id).toBeTruthy(); expect(EXTRAS[id], id).toBeTruthy(); }
  });
});

describe.each(FINISHED)('finished lesson %s', (id) => {
  it('its course file: the intro card, 10 practice tasks (4 Easy, 4 Medium, 2 Hard) and 1 assignment', () => {
    expect(courseFileProblems(COURSE_FILES[id], id)).toEqual([]);
  });
  it('its step-through: 4 to 7 steps, one guess, a common mistake, the new words in Telugu first', () => {
    expect(stepsProblems(STEPS[id], id)).toEqual([]);
  });
  it('its extras: a one-page cheat sheet and 5 MCQs', () => {
    expect(extrasProblems(EXTRAS[id], id)).toEqual([]);
  });
});
