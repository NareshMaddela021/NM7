// nm7 Courses, Excel for data analysts: every Excel lesson file is checked here (the course mode's own rules for a
// finished lesson, its course file and extras, are in lib/excelcourse/content.test.js) (lib/lessons/lessons.test.js checks the
// SQL ones). The stored snapshots must be exactly what the recorder gives when it plays the lesson's actions on the
// real engine (so every number, formula, arrow and tracker line on screen is right), the plan and the file agree, every
// lesson has a Guess step (its right option checked against the recording) and a Common mistake step, Try it's solution is
// right, its starter is wrong and gets a hint for the classic mistake, and Practise links 3 real Easy/Medium/Hard tasks.
import { readFileSync, readdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import COURSE from '../../content/courses/excel/course.json';
import { endOf, fillLesson, lessonText } from './steps';
import { hintFor, judge } from './judge';
import { refsOf } from './formula';
import { labelOf } from '../lessons/labels';

const DIR = fileURLToPath(new URL('../../content/courses/excel/lessons/', import.meta.url));
const TASK_DIR = fileURLToPath(new URL('../../content/excel/tasks/', import.meta.url));
const FILES = readdirSync(DIR).filter((f) => f.endsWith('.json')).sort();
const LESSONS = FILES.map((f) => ({ file: f, text: readFileSync(DIR + f, 'utf8'), lesson: JSON.parse(readFileSync(DIR + f, 'utf8')) }));
const TASKS = readdirSync(TASK_DIR).filter((f) => f.endsWith('.json')).flatMap((f) => JSON.parse(readFileSync(TASK_DIR + f, 'utf8')).tasks);
const TASK_IDS = new Set(TASKS.map((x) => x.id));
const PLANNED = COURSE.chapters.flatMap((c, ci) => c.lessons.map((l, li) => ({ ...l, chapter: ci + 1, n: li + 1 })));
const LABELS = ['concept', 'result', 'guess', 'mistake'];

describe('the Excel course plan', () => {
  it('has 18 chapters and 71 lessons with course ids; the 49 lessons of chapters 1 to 11 have their files, a new one only once written', () => {
    expect(COURSE.chapters).toHaveLength(18);
    expect(PLANNED).toHaveLength(71);
    PLANNED.forEach((l) => expect(l.id).toBe(`excel-${l.chapter}-${l.n}`));
    expect(PLANNED.find((l) => l.id === 'excel-2-3').title).toBe('Absolute references - lock a cell with $');
    const ids = FILES.map((f) => f.replace('.json', ''));
    expect(ids.filter((id) => PLANNED.find((l) => l.id === id)?.chapter <= 11).sort()).toEqual(PLANNED.filter((l) => l.chapter <= 11).map((l) => l.id).sort());
    for (const id of ids) expect(PLANNED.some((l) => l.id === id), id).toBe(true);
  });
  it('has the reference lesson', () => expect(FILES).toContain('excel-2-3.json'));
});

// a lesson of chapters 12 to 18 is new in the course mode: no Try it and no old Practise tasks (its practice is its
// course file, lib/excelcourse)
const isNew = (lesson) => lesson.chapter >= 12;

describe.each(LESSONS)('$file', ({ file, text, lesson }) => {
  it('is stored exactly as the engine records it (run node scripts/excel-steps.mjs)', () => {
    expect(text).toBe(lessonText(fillLesson(lesson)));
  });
  it('matches the course plan', () => {
    const plan = PLANNED.find((l) => l.id === lesson.id);
    expect(file).toBe(`${lesson.id}.json`);
    expect(plan).toBeTruthy();
    expect([lesson.course, lesson.chapter, lesson.n, lesson.title, lesson.scene]).toEqual(['excel', plan.chapter, plan.n, plan.title, 'excel']);
    expect(lesson.goal.length).toBeGreaterThan(10);
    expect(['beginner', 'intermediate', 'advanced']).toContain(lesson.level);
  });
  it('has 4 to 9 steps, a Guess step checked against the recording, a Common mistake step and a Where it is used box', () => {
    expect(lesson.steps.length).toBeGreaterThanOrEqual(4);
    expect(lesson.steps.length).toBeLessThanOrEqual(9);
    lesson.steps.forEach((s) => { expect(LABELS).toContain(labelOf(s.label)); expect(s.title && s.text).toBeTruthy(); });
    expect(lesson.steps.some((s) => labelOf(s.label) === 'mistake')).toBe(true);
    expect(lesson.steps.some((s) => s.where?.length)).toBe(true);
    const guesses = lesson.steps.map((s, k) => [s, k]).filter(([s]) => s.guess);
    expect(guesses.length).toBeGreaterThan(0);
    for (const [s, k] of guesses) {
      const g = s.guess;
      expect(s.label).toBe('guess');
      expect(g.options.length).toBeGreaterThanOrEqual(2);
      expect(g.options.length).toBeLessThanOrEqual(4);
      expect(new Set(g.options).size).toBe(g.options.length);
      expect(g.right && g.wrong).toBeTruthy();
      expect(/^(right|not quite)/i.test(g.right) || /^(right|not quite)/i.test(g.wrong)).toBe(false);
      const end = endOf(lesson, k);
      const { cell, as = 'value' } = g.verify;
      const m = /^([A-Z]+)(\d+)$/.exec(cell);
      const col = [...m[1]].reduce((x, ch) => x * 26 + ch.charCodeAt(0) - 64, 0) - 1;
      const shown = as === 'formula' ? end.f?.[cell] : end.g[Number(m[2]) - 1][col];
      expect(shown, `${lesson.id} step ${k + 1}`).toBe(g.options[g.answer]);
    }
  });
  it('has recap lines and 2 to 4 key points', () => {
    expect(lesson.recap.length).toBeGreaterThanOrEqual(2);
    expect(lesson.keyPoints.length).toBeGreaterThanOrEqual(2);
    expect(lesson.keyPoints.length).toBeLessThanOrEqual(4);
  });
  it('Try it: the solution is right, the starter is wrong and gets a hint for the classic mistake', () => {
    if (isNew(lesson)) { expect(lesson.tryIt).toBeUndefined(); return; }
    const tr = { ...lesson.tryIt, sheet: lesson.tryIt.sheet || lesson.sheet };
    expect(tr.task.length).toBeGreaterThan(20);
    expect(refsOf(tr.solution).length).toBeGreaterThan(0);
    expect(judge(tr, tr.solution).ok).toBe(true);
    if (tr.starter) {
      const r = judge(tr, tr.starter);
      expect(r.ok).toBe(false);
      expect(r.hint).not.toBe(tr.hint);
      expect(r.hint).toBe(hintFor(tr, tr.starter, r.reason, r.cells));
    }
    expect(judge(tr, '1620').reason).toBe('notFormula');
  });
  it('Practise links 3 different Excel practice tasks', () => {
    if (isNew(lesson)) { expect(lesson.practice).toBeUndefined(); return; }
    expect(lesson.practice).toHaveLength(3);
    expect(new Set(lesson.practice).size).toBe(3);
    lesson.practice.forEach((id) => expect(TASK_IDS.has(id), id).toBe(true));
  });
  it('keeps all learning inside nm7 (no links)', () => {
    expect(text).not.toMatch(/https?:|www\.|\.com\b/i);
  });
});
