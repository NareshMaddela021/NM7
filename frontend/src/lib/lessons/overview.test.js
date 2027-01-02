// nm7 Courses, the course page's overview (PR L2, lib/lessons/overview.js): the build's lesson index matches the lesson
// and extras files, the step dots follow the 6-step lesson's own rules (Watch only with a video, the extras steps only
// with content), total hours add up as the page says, This course includes counts only what exists, and every course
// has an intro and 5 or 6 What you'll learn points.
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import { COURSE_CARDS, courseById } from './index';
import { applicableSteps } from './steps';
import { ASSIGNMENT_ENGINES } from './extras';
import { DOT_ENGINES, EST, STEPS, chapterSheets, courseHours, courseIncludes, lessonDots, lessonMeta, lessonSteps, loadCourseWords, stepTotals } from './overview';
import { STEPS as LESSON_STEPS } from './steps';

const root = fileURLToPath(new URL('../../content/courses/', import.meta.url));
const json = (p) => JSON.parse(readFileSync(p, 'utf8'));
const LIVE = COURSE_CARDS.filter((c) => c.status === 'live').map((c) => c.course);

describe('the lesson index (vite.config.js __NM7_LESSON_META__)', () => {
  it('uses the 6-step lesson\'s steps and engines', () => {
    expect(STEPS).toEqual(LESSON_STEPS);
    expect(DOT_ENGINES).toEqual(ASSIGNMENT_ENGINES);
  });
  it('matches every lesson file and extras file', () => {
    for (const course of LIVE) {
      for (const l of course.lessons.filter((x) => x.live)) {
        const file = json(join(root, course.id, 'lessons', `${l.id}.json`));
        const xp = join(root, course.id, 'extras', `${l.id}.json`);
        const x0 = existsSync(xp) ? json(xp) : null;
        // Plan SQLP: a SQL course lesson's one assignment is its last course question (vite.config.js counts it)
        const qp = join(root, '..', 'sqlcourse', 'questions', `${l.id}.json`);
        const own = course.id === 'sql' && existsSync(qp) && json(qp).questions.some((q) => q.kind === 'assignment');
        const x = own ? { ...x0, assignment: { engine: 'sql' } } : x0;
        const m = lessonMeta(course, l);
        expect(m.minutes, l.id).toBe(file.minutes ?? course.minutesPerLesson);
        expect(m.video, l.id).toBe(!!file.video?.src);
        expect(m.cheatSheet, l.id).toBe(!!x?.cheatSheet);
        expect(m.quiz, l.id).toBe(Array.isArray(x?.quiz) && x.quiz.length > 0);
        // the dots are the steps the lesson page counts (lib/lessons/steps.js on the real files)
        expect(lessonSteps(course, l), l.id).toEqual(applicableSteps(file, x));
      }
    }
  });
});

const sql = courseById('sql');
const l11 = sql.lessons.find((l) => l.id === 'sql-1-1');
const l12 = sql.lessons.find((l) => l.id === 'sql-1-2');
const dsa = courseById('dsa'); // the DSA course gains extras chapter by chapter
const hasExtras = (course, l) => existsSync(join(root, course.id, 'extras', `${l.id}.json`));
// a DSA lesson still without extras; once every DSA chapter has them, a lesson of another course without extras
const bareCourse = [dsa, ...['excel', 'web', 'aptitude', 'ai', 'git'].map(courseById)].find((c) => c.lessons.some((l) => l.live && !hasExtras(c, l)));
const d11 = bareCourse.lessons.find((l) => l.live && !hasExtras(bareCourse, l));

describe('step dots', () => {
  it('a lesson with extras has 5 dots (no video: Watch is not there), one without has Understand and Practise', () => {
    expect(lessonDots(sql, l11).map((d) => d.has)).toEqual([false, true, true, true, true, true]);
    expect(hasExtras(bareCourse, d11)).toBe(false);
    if (bareCourse !== dsa) expect(dsa.lessons.every((l) => l.live && hasExtras(dsa, l))).toBe(true);
    expect(lessonDots(bareCourse, d11).filter((d) => d.has).map((d) => d.step)).toEqual(['understand', 'practise']);
  });
  it('a dot is done from the saved steps, and only for a step the lesson has', () => {
    const dots = lessonDots(sql, l11, ['understand', 'quiz', 'watch']);
    expect(dots.filter((d) => d.done).map((d) => d.step)).toEqual(['understand', 'quiz']);
  });
  it('a lesson finished before the 6 steps shows Understand and Practise done, nothing else assumed', () => {
    expect(lessonDots(sql, l11, [], true).filter((d) => d.done).map((d) => d.step)).toEqual(['understand', 'practise']);
    expect(lessonDots(sql, l11, ['quiz'], true).filter((d) => d.done).map((d) => d.step)).toEqual(['quiz']);
  });
  it('Watch has a dot only with a video', () => {
    const meta = { 'sql/sql-1-2': { v: 1 } };
    expect(lessonDots(sql, l12, ['watch'], false, meta)[0]).toEqual({ step: 'watch', has: true, done: true });
    expect(lessonDots(sql, l12, ['watch'])[0]).toEqual({ step: 'watch', has: false, done: false });
  });
  it('step totals count the dots that are there', () => {
    const live = sql.lessons.filter((l) => l.live).length;
    const t = stepTotals(sql, { 'sql-1-1': ['understand', 'quiz'] }, { 'sql-1-2': 1 });
    const extras = sql.lessons.filter((l) => l.live && hasExtras(sql, l)).length;
    expect(extras).toBe(live); // every SQL lesson has its extras
    expect(t.total).toBe(live * 2 + extras * 3); // 2 steps each, 3 more for each lesson with extras
    expect(t.done).toBe(2 + 2);
  });
});

describe('This course includes and total hours', () => {
  it('counts from the files, leaving out what does not exist', () => {
    const inc = Object.fromEntries(courseIncludes(sql).map((r) => [r.key, r.n]));
    const live = sql.lessons.filter((l) => l.live).length;
    const sheets = sql.lessons.filter((l) => l.live && existsSync(join(root, 'sql', 'extras', `${l.id}.json`)) && json(join(root, 'sql', 'extras', `${l.id}.json`)).cheatSheet).length;
    expect(inc.lessons).toBe(live);
    expect(inc.cheatSheets).toBe(sheets);
    expect(inc.cheatSheets).toBeGreaterThan(0);
    expect(inc.quizzes).toBeGreaterThan(0);
    expect(inc.assignments).toBeGreaterThan(0);
    expect(inc.chapterQuizzes).toBe(readdirSync(join(root, 'sql', 'quizzes')).filter((f) => sql.chapters.some((c) => `${c.quiz}.json` === f)).length);
    expect(inc.certificate).toBe(1);
    expect(inc.videos).toBeUndefined(); // no lesson has a video yet
    expect(inc.exam).toBeUndefined(); // no course exam yet (PR L3)
    expect(Object.values(inc).every((n) => n > 0)).toBe(true);
  });
  it('shows a video count and the exam once they exist', () => {
    const inc = courseIncludes({ ...sql, exam: { id: 'sql-exam' } }, { 'sql/sql-1-2': { v: 1 } });
    expect(inc.find((r) => r.key === 'videos')?.n).toBe(1);
    expect(inc.some((r) => r.key === 'exam')).toBe(true);
    expect(inc.some((r) => r.key === 'cheatSheets')).toBe(false); // this index has none
  });
  it('total hours are the lesson minutes plus each extra at its estimate, rounded to the half hour', () => {
    const h = courseHours(sql);
    const live = sql.lessons.filter((l) => l.live);
    const inc = Object.fromEntries(courseIncludes(sql).map((r) => [r.key, r.n]));
    const want = live.reduce((a, l) => a + lessonMeta(sql, l).minutes, 0)
      + inc.cheatSheets * EST.cheatSheet + inc.quizzes * EST.quiz + inc.assignments * EST.assignment + inc.chapterQuizzes * EST.chapterQuiz;
    expect(h.minutes).toBe(want);
    expect(h.parts.reduce((a, p) => a + p.minutes, 0)).toBe(want);
    expect(h.parts.map((p) => p.key)).toEqual(['lessons', 'cheatSheet', 'quiz', 'assignment', 'chapterQuiz']);
    expect(h.hours).toBe(Math.round(want / 30) / 2);
  });
  it('a lesson with its own minutes counts them', () => {
    const base = courseHours(sql, {});
    const more = courseHours(sql, { 'sql/sql-1-1': { m: 12 } });
    expect(more.parts[0].minutes - base.parts[0].minutes).toBe(12 - sql.minutesPerLesson);
  });
  it('chapter cheat sheets are the live lessons with one, in order', () => {
    expect(chapterSheets(sql, sql.chapters[0]).map((l) => l.id)).toContain('sql-1-1');
    expect(chapterSheets(sql, sql.chapters[1]).map((l) => l.id)).toEqual(sql.chapters[1].lessons.filter((l) => l.live).map((l) => l.id));
    expect(chapterSheets(dsa, dsa.chapters[0]).map((l) => l.id)).toContain('dsa-b1-1'); // 1.1 print has the first DSA cheat sheet
    for (const ch of dsa.chapters) {
      expect(chapterSheets(dsa, ch).map((l) => l.id), ch.id).toEqual(ch.lessons.filter((l) => l.live && hasExtras(dsa, l)).map((l) => l.id));
    }
    const bare = dsa.chapters.find((ch) => ch.lessons.every((l) => !hasExtras(dsa, l)));
    if (bare) expect(chapterSheets(dsa, bare)).toEqual([]);
  });
});

describe('every course has its overview words', () => {
  it('an intro and 5 or 6 different What you\'ll learn points', async () => {
    expect(LIVE.map((c) => c.id).sort()).toEqual(['ag', 'ai', 'aptitude', 'da', 'dl', 'dsa', 'excel', 'ge', 'git', 'js', 'ml', 'mlops', 'nl', 'pb', 'pe', 'pm', 'py', 'sql', 'st', 'web']);
    for (const c of LIVE) {
      const w = await loadCourseWords(c.id);
      expect(w.intro?.length, c.id).toBeGreaterThan(80);
      expect(w.learn.length, c.id).toBeGreaterThanOrEqual(5);
      expect(w.learn.length, c.id).toBeLessThanOrEqual(6);
      expect(new Set(w.learn).size, c.id).toBe(w.learn.length);
      // a course whose lessons are still being written (js: the shell first, chapters by PR) has no hours yet
      if (c.lessons.some((l) => l.live)) expect(courseHours(c).hours, c.id).toBeGreaterThan(0);
    }
    expect(await loadCourseWords('python')).toBeNull(); // a course not live yet has none
  });
});
