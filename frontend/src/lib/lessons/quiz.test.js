// nm7 Courses chapter quizzes (browser side): every chapter of the SQL, DSA and Aptitude course.json has its quiz file with 5 questions of 2 to
// 4 options, and no file holds an answer or an explanation (the server marks the answers: backend
// app/lessons/quiz_keys.json, checked against these files by backend tests/test_course_quizzes.py).
import { describe, expect, it } from 'vitest';
import COURSE from '../../content/courses/sql/course.json';
import DSA from '../../content/courses/dsa/course.json';
import APT from '../../content/courses/aptitude/course.json';
import { QUIZ_PASS, QUIZ_QUESTIONS, hasQuiz, loadQuiz, quizProgress } from './quiz';

const FILES = import.meta.glob('../../content/courses/*/quizzes/*.json', { eager: true, import: 'default' });

describe('chapter quizzes', () => {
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
    for (const ch of DSA.chapters) {
      expect(hasQuiz('dsa', ch.quiz), ch.id).toBe(true);
      const q = await loadQuiz('dsa', ch.quiz);
      expect(q).toMatchObject({ id: ch.quiz, course: 'dsa' });
      expect(q.questions).toHaveLength(QUIZ_QUESTIONS);
      for (const item of q.questions) expect(item.options.length).toBeGreaterThanOrEqual(2);
    }
    for (const ch of APT.chapters) {
      expect(hasQuiz('aptitude', ch.quiz), ch.id).toBe(true);
      const q = await loadQuiz('aptitude', ch.quiz);
      expect(q).toMatchObject({ id: ch.quiz, course: 'aptitude' });
      expect(q.questions).toHaveLength(QUIZ_QUESTIONS);
      // each question names the lesson of its own chapter that it tests
      for (const item of q.questions) expect(ch.lessons.map((l) => l.id), item.q).toContain(item.lesson);
    }
    expect(Object.keys(FILES)).toHaveLength(10 + 16 + 11);
    expect(QUIZ_PASS).toBe(4);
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
    expect(quizProgress(DSA, { 'dsa-q16': { passed: true } })).toEqual({ done: 1, total: 16 });
    expect(quizProgress(APT, { 'aptitude-q0': { passed: true }, 'aptitude-q10': { passed: false } })).toEqual({ done: 1, total: 11 });
  });
});
