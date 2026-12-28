// nm7 Courses chapter quizzes (browser side): every chapter of the SQL, DSA, Excel, web and Aptitude course.json has its quiz file with 5 questions of 2 to
// 4 options, and no file holds an answer or an explanation (the server marks the answers: backend
// app/lessons/quiz_keys.json, checked against these files by backend tests/test_course_quizzes.py).
import { describe, expect, it } from 'vitest';
import COURSE from '../../content/courses/sql/course.json';
import DSA from '../../content/courses/dsa/course.json';
import EXCEL from '../../content/courses/excel/course.json';
import WEB from '../../content/courses/web/course.json';
import APT from '../../content/courses/aptitude/course.json';
import { QUIZ_PASS, QUIZ_QUESTIONS, hasQuiz, loadQuiz, quizProgress } from './quiz';
import { listedQuizzes, quizListed } from './quizLite';

const FILES = import.meta.glob('../../content/courses/*/quizzes/*.json', { eager: true, import: 'default' });
const PLANS = import.meta.glob('../../content/courses/*/course.json', { eager: true, import: 'default' });

describe('chapter quizzes', () => {
  it('the course page list of quizzes (quizLite.js) is exactly the quiz files', () => {
    const files = Object.keys(FILES).map((p) => p.match(/courses\/(\w+)\/quizzes\/([\w-]+)\.json$/)).map((m) => `${m[1]}/${m[2]}`).sort();
    expect(listedQuizzes().map((id) => `${id.split('-q')[0]}/${id}`).sort()).toEqual(files);
    for (const plan of Object.values(PLANS)) {
      for (const ch of plan.chapters || []) expect(quizListed(plan.id, ch.quiz), ch.id).toBe(hasQuiz(plan.id, ch.quiz));
    }
    expect(quizListed('sql', 'sql-q11')).toBe(false);
    expect(quizListed('sql', 'sql-q01')).toBe(false);
    expect(quizListed('sql', 'dsa-q1')).toBe(false);
    expect(quizListed('nope', 'nope-q1')).toBe(false);
    expect(quizListed('sql', undefined)).toBe(false);
  });

  it('every chapter has a quiz of 5 questions', async () => {
    expect(COURSE.chapters).toHaveLength(10);
    for (const ch of COURSE.chapters) {
      expect(hasQuiz('sql', ch.quiz), ch.id).toBe(true);
      const q = await loadQuiz('sql', ch.quiz);
      expect(q.id).toBe(ch.quiz);
      expect(q.questions).toHaveLength(QUIZ_QUESTIONS);
      for (const item of q.questions) {
        expect(item.q.length).toBeGreaterThan(10);
        expect(item.options.length).toBeGreaterThanOrEqual(2);
        expect(item.options.length).toBeLessThanOrEqual(4);
      }
    }
    // DSA (PLAN DSA-BEGINNER): a chapter names its quiz (dsa-q<20+n>) when its file arrives
    for (const ch of DSA.chapters.filter((c) => c.quiz)) {
      expect(ch.quiz).toBe(`dsa-q${20 + Number(ch.id.replace('dsa-ch', ''))}`);
      expect(hasQuiz('dsa', ch.quiz), ch.id).toBe(true);
      const q = await loadQuiz('dsa', ch.quiz);
      expect(q).toMatchObject({ id: ch.quiz, course: 'dsa' });
      expect(q.questions).toHaveLength(QUIZ_QUESTIONS);
      for (const item of q.questions) expect(item.options.length).toBeGreaterThanOrEqual(2);
    }
    // PR APT-L: every chapter names its 15-question quiz (aptitude-q<20 + n>, up to 5 options, each question on a lesson
    // of that chapter); the 11 old 5-question quizzes keep their files on the chapters that hold their lessons
    for (const ch of APT.chapters) {
      const n = Number(ch.id.replace('aptitude-ch', ''));
      expect(ch.quiz).toBe(`aptitude-q${20 + n}`);
      expect(hasQuiz('aptitude', ch.quiz), ch.id).toBe(true);
      const q = await loadQuiz('aptitude', ch.quiz);
      expect(q).toMatchObject({ id: ch.quiz, course: 'aptitude', chapter: n });
      expect(q.questions).toHaveLength(15);
      const lessons = ch.lessons.map((l) => l.id);
      for (const item of q.questions) { expect(lessons, item.q).toContain(item.lesson); expect(item.options.length).toBeLessThanOrEqual(5); }
    }
    const aptIds = APT.chapters.flatMap((c) => c.lessons.map((l) => l.id));
    for (let old = 0; old <= 10; old += 1) {
      const q = await loadQuiz('aptitude', `aptitude-q${old}`);
      expect(q.questions).toHaveLength(QUIZ_QUESTIONS);
      for (const item of q.questions) { expect(aptIds, item.q).toContain(item.lesson); expect(item.lesson.startsWith(`aptitude-${old}-`), item.q).toBe(true); }
    }
    for (const ch of WEB.chapters) {
      expect(hasQuiz('web', ch.quiz), ch.id).toBe(true);
      const q = await loadQuiz('web', ch.quiz);
      expect(q).toMatchObject({ id: ch.quiz, course: 'web' });
      expect(q.questions).toHaveLength(QUIZ_QUESTIONS);
      for (const item of q.questions) expect(item.options.length).toBeGreaterThanOrEqual(2);
    }
    expect(Object.keys(FILES).filter((p) => p.includes('/sql/'))).toHaveLength(10);
    expect(Object.keys(FILES).filter((p) => p.includes('/dsa/'))).toHaveLength(DSA.chapters.filter((c) => c.quiz).length);
    expect(Object.keys(FILES).filter((p) => p.includes('/web/'))).toHaveLength(10);
    expect(Object.keys(FILES).filter((p) => p.includes('/aptitude/'))).toHaveLength(11 + 22); // the old 11 and the 22 chapter quizzes
    // one quiz file per chapter that names a quiz, in every course (courses without quizzes yet add none), and the 11
    // old Aptitude quizzes that keep their files
    const planned = Object.values(PLANS).flatMap((c) => c.chapters || []).filter((ch) => ch.quiz).length;
    expect(Object.keys(FILES)).toHaveLength(planned + 11);
    expect(QUIZ_PASS).toBe(4);
  });

  it('Excel: every chapter has a quiz whose questions point at lessons of that chapter (E3)', async () => {
    expect(EXCEL.chapters).toHaveLength(18); // PR EXCEL-L; chapters 12 to 14 have their quizzes, 15 to 18 none yet
    expect(EXCEL.chapters.slice(14).every((ch) => ch.quiz === null)).toBe(true);
    expect(EXCEL.certificate?.title).toBe('Excel for data analysts');
    for (const ch of EXCEL.chapters.slice(0, 14)) {
      expect(hasQuiz('excel', ch.quiz), ch.id).toBe(true);
      const q = await loadQuiz('excel', ch.quiz);
      expect(q.id).toBe(ch.quiz);
      expect(q.questions).toHaveLength(QUIZ_QUESTIONS);
      const mine = new Set(ch.lessons.map((l) => l.id));
      for (const item of q.questions) {
        expect(mine.has(item.lesson), `${ch.quiz} ${item.lesson}`).toBe(true);
        expect(item.options.length).toBeGreaterThanOrEqual(2);
        expect(item.options.length).toBeLessThanOrEqual(4);
      }
    }
    expect(Object.keys(FILES).filter((p) => p.includes('/excel/'))).toHaveLength(14);
  });

  it('never ships the answers to the browser', () => {
    for (const [path, quiz] of Object.entries(FILES)) {
      const text = JSON.stringify(quiz);
      expect(text, path).not.toMatch(/"(answer|key|why|correct)"/);
      expect(text, path).not.toMatch(/https?:|www\./i);
    }
  });

  it('counts the quizzes passed', () => {
    expect(quizProgress(COURSE, { 'sql-q1': { passed: true }, 'sql-q2': { passed: false } })).toEqual({ done: 1, total: 10 });
    expect(quizProgress(COURSE, undefined)).toEqual({ done: 0, total: 10 });
    expect(hasQuiz('sql', 'sql-q99')).toBe(false);
    const dsaQuizzes = DSA.chapters.filter((c) => c.quiz).length;
    expect(quizProgress(DSA, { 'dsa-q16': { passed: true } })).toEqual({ done: 0, total: dsaQuizzes }); // old quiz ids never count
    expect(quizProgress(WEB, { 'web-q0': { passed: true }, 'web-q9': { passed: true } })).toEqual({ done: 2, total: 10 });
    // Aptitude: a chapter is counted by its 15-question quiz; an old 5-question pass (still kept) is not one of them
    expect(quizProgress(APT, { 'aptitude-q0': { passed: true }, 'aptitude-q21': { passed: true }, 'aptitude-q42': { passed: false } })).toEqual({ done: 1, total: 22 });
  });
});
