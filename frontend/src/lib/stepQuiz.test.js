import { describe, expect, it } from 'vitest';
import { QUIZZES, newAttempt, passMark, quizFor, quizState, taskId } from './stepQuiz';
import { ROADMAPS } from './learnPaths';

describe('step quizzes', () => {
  it('pass mark is 70%: 7 of 10, 4 of 5', () => {
    expect(passMark(10)).toBe(7);
    expect(passMark(5)).toBe(4);
  });

  it('has a quiz for AI Engineer steps 1-9, with tasks for 1-8', () => {
    const steps = ROADMAPS['ai-engineer'].steps.map((s) => s.id);
    for (const id of steps.slice(0, 9)) expect(quizFor('ai-engineer', id)?.questions.length, id).toBe(id === 's9' ? 5 : 10);
    for (const id of steps.slice(0, 8)) expect(quizFor('ai-engineer', id).tasks, id).toHaveLength(2);
    expect(quizFor('ai-engineer', 's10')).toBe(null);
    expect(quizFor('ai-engineer', 's9').tasks).toEqual([]);
  });

  it('every question has 4 options, a right answer, a reason and a level (about 4/4/2 per step)', () => {
    for (const step of Object.values(QUIZZES['ai-engineer'].steps)) {
      for (const q of step.questions) {
        expect(q.options).toHaveLength(4);
        expect(q.answer).toBeGreaterThanOrEqual(0);
        expect(q.answer).toBeLessThan(4);
        expect(q.why.length).toBeGreaterThan(5);
        expect(['easy', 'medium', 'hard']).toContain(q.level);
      }
      if (step.questions.length === 10) expect(step.questions.filter((q) => q.level === 'hard')).toHaveLength(2);
    }
  });

  it('shuffles the options but keeps the right answer right', () => {
    const qs = quizFor('ai-engineer', 's1').questions;
    let n = 0;
    const rand = () => { n = (n * 9301 + 49297) % 233280; return n / 233280; };
    const a = newAttempt(qs, rand);
    a.forEach((q, i) => {
      expect(q.options[q.answer]).toBe(qs[i].options[qs[i].answer]);
      expect([...q.options].sort()).toEqual([...qs[i].options].sort());
    });
    expect(a.some((q, i) => q.options.join() !== qs[i].options.join())).toBe(true);
  });

  it('reads the best score and Passed from progress', () => {
    expect(quizState({ quiz: { s1: { pct: 80, score: 8, total: 10, passed: true } } }, 's1').passed).toBe(true);
    expect(quizState({}, 's1')).toEqual({ best: null, passed: false });
    expect(taskId('s1', 0)).toBe('s1-task-1');
  });
});
