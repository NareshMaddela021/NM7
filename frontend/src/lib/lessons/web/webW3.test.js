// How the web works and APIs, W3: chapters 7 to 9 are live, the Hard API practice tasks, the 10 chapter quizzes (words
// taught by the end of their chapter: webLessons.test.js checks that), the certificate in the course plan, and the
// connections: Networking and security questions review a lesson, SQL lesson 1 links to What happens when you type a
// URL, Home's Start and Continue cards and the Full Stack Developer path. The checks and a right and a wrong request of
// every task run against the real practice API in backend/tests/test_practice_api.py. Fake data only.
import { readdirSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import COURSE from '../../../content/courses/web/course.json';
import HARD from '../../../content/courses/web/practice/hard.json';
import EASY from '../../../content/courses/web/practice/easy.json';
import LINKS from '../../../content/courses/web/links.json';
import MCQS from '../../../content/aptitude/questions/networking-security.json';
import ROADMAP from '../../../content/roadmaps/full-stack-developer.json';
import { courseById, lessonInfo } from '../index';
import { WEB_STEPS, continueCourse, courseTasks, isCourseStep, mcqReviewLesson, relatedLessons, startCourse } from '../links';
import { METHODS, PRACTICE_HOST } from './tester';

const DIR = join(__dirname, '../../../content/courses/web');
const FILES = Object.fromEntries(readdirSync(join(DIR, 'lessons')).map((f) => [f.replace('.json', ''), f]));
const LESSON_FILES = import.meta.glob('../../../content/courses/web/lessons/*.json', { eager: true, import: 'default' });
const LESSONS = Object.values(LESSON_FILES);
const W3 = COURSE.chapters.slice(7).flatMap((c) => c.lessons.map((l) => l.id));

describe('chapters 7 to 9 (W3)', () => {
  it('are all live: speed, security, real apps and interviews', () => {
    expect(W3).toHaveLength(14);
    for (const id of W3) {
      expect(FILES[id], id).toBeTruthy();
      expect(lessonInfo('web', id).live).toBe(true);
    }
  });
  it('link Hard tasks from their Practise, and the security lessons use only the sandbox', () => {
    const hard = new Set(HARD.tasks.map((t) => t.id));
    for (const l of LESSONS.filter((x) => x.chapter >= 7)) {
      expect(l.practice.some((p) => hard.has(p)), l.id).toBe(true);
      expect(l.tryIt.solution.url.startsWith(`https://${PRACTICE_HOST}/api`), l.id).toBe(true);
    }
  });
});

describe('the Hard API practice tasks', () => {
  it('are about a third of the bank, numbered api-h1 on, each ready on the tester', () => {
    expect(HARD.level).toBe('hard');
    expect(HARD.tasks.length).toBeGreaterThanOrEqual(30);
    HARD.tasks.forEach((t, k) => {
      expect(t.id).toBe(`api-h${k + 1}`);
      expect(t.title && t.task && t.hint).toBeTruthy();
      expect(METHODS).toContain(t.start.method);
      expect(t.start.url.startsWith(`https://${PRACTICE_HOST}/api`)).toBe(true);
      expect(Array.isArray(t.start.headers) && typeof t.start.body === 'string').toBe(true);
      (t.hints || []).forEach((h) => { expect(Object.keys(h.when).length).toBeGreaterThan(0); expect(h.text.length).toBeGreaterThan(10); });
    });
    const titles = [...EASY.tasks, ...HARD.tasks].map((t) => t.title);
    expect(new Set(titles).size).toBe(titles.length);
  });
  it('never hold the check or a right answer (the server keeps those)', () => {
    for (const t of HARD.tasks) expect(Object.keys(t).sort()).toEqual(expect.arrayContaining(['id', 'title', 'task', 'start', 'hint']));
    expect(JSON.stringify(HARD)).not.toMatch(/"(check|solution|wrong|setup)"/);
  });
});

describe('quizzes and the certificate', () => {
  it('every chapter, 0 to 9, has its quiz and the course has a certificate', () => {
    expect(COURSE.chapters.map((c) => c.quiz)).toEqual(COURSE.chapters.map((_, n) => `web-q${n}`));
    expect(COURSE.certificate).toMatchObject({ title: 'How the web works and APIs' });
    expect(courseById('web').chapters.find((c) => c.n === 7).quiz).toBe('web-q7');
  });
});

describe('connections', () => {
  it('every Networking and security question a live lesson lists reviews the first lesson that lists it', () => {
    const ids = new Set(MCQS.map((q) => q.id));
    const order = COURSE.chapters.flatMap((c) => c.lessons.map((l) => l.id));
    const firstOf = {};
    for (const id of order) for (const q of LESSON_FILES[`../../../content/courses/web/lessons/${id}.json`]?.mcqs || []) firstOf[q] ??= id;
    expect(LINKS.review).toEqual(firstOf);
    for (const q of Object.keys(LINKS.review)) expect(ids.has(q), q).toBe(true);
    expect(mcqReviewLesson('apt-networking-security-h12')).toMatchObject({ id: 'web-8-3', title: 'XSS', to: '/me/courses/web/web-8-3' });
    expect(mcqReviewLesson('apt-networking-security-e1')).toBeNull(); // the OSI layers: no lesson on it
  });
  it('SQL lesson 1 links to What happens when you type a URL', () => {
    expect(relatedLessons('sql-1-1')).toEqual([expect.objectContaining({ id: 'web-3-1', course: 'web', to: '/me/courses/web/web-3-1' })]);
    expect(relatedLessons('sql-1-2')).toEqual([]);
  });
  it('Home: a web lesson done means Continue (the web course), not Start', () => {
    expect(startCourse({ 'web-7-1': 3 })).toBeNull();
    const c = continueCourse({ 'web-7-1': 3 });
    expect(c).toMatchObject({ course: { id: 'web', to: '/me/courses/web' }, done: 1, total: 44 });
    expect(c.lesson.to.startsWith('/me/courses/web/')).toBe(true);
    expect(continueCourse({ 'web-7-1': 9, 'sql-1-1': 5 }).course.id).toBe('web');
    expect(continueCourse({ 'web-7-1': 5, 'sql-1-1': 9 }).course.id).toBe('sql');
  });
  it('the Full Stack Developer path: its web steps get course tasks for live blocks, linking inside nm7', () => {
    const titles = ROADMAP.steps.map((s) => s.title);
    for (const t of Object.keys(WEB_STEPS)) expect(titles, t).toContain(t);
    const step = ROADMAP.steps.find((s) => s.title === 'APIs, authentication and security');
    expect(isCourseStep(step)).toBe(true);
    const tasks = courseTasks(step, { 'web-8-1': 1 });
    const late = tasks.find((t) => t.id === 'web-ch7-9');
    expect(late).toMatchObject({ text: 'Finish How the web works course chapters 7 to 9', done: 1, total: 14, to: '/me/courses/web/web-7-1' });
    for (const t of tasks) expect(t.to.startsWith('/me/courses/web')).toBe(true);
    const first = courseTasks(ROADMAP.steps.find((s) => s.title === 'How the web works, HTML and CSS'), {});
    expect(first).toEqual([expect.objectContaining({ id: 'web-ch0-3', total: 16, finished: false })]);
    expect(courseTasks({ id: 's2', title: 'JavaScript' }, {})).toEqual([]);
  });
});
