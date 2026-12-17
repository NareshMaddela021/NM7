// SQL course mode (PR CM3): the coding questions of the 3 new lessons (1.3 Data types, 5.9 Views, 8.1 CREATE ALTER DROP
// TABLE) in the PR CM4 question format (content/sqlcourse/questions/<lessonId>.json). PR CM4's own test checks every
// question file in full against the sample databases; this one keeps the shape, the numbers and the database.
import { describe, expect, it } from 'vitest';
import { chapterOf, displayNumber } from './order';

const FILES = import.meta.glob('../../content/sqlcourse/questions/{sql-1-types,sql-5-views,sql-8-ddl}.json', { eager: true, import: 'default' });
const byLesson = Object.fromEntries(Object.values(FILES).map((f) => [f.lesson, f]));

describe.each(['sql-1-types', 'sql-5-views', 'sql-8-ddl'])('%s coding questions', (id) => {
  const file = byLesson[id];
  it('has 3 practice questions (Easy, Medium, Hard) and 1 assignment, numbered in the new order', () => {
    expect(file).toBeTruthy();
    expect(file.questions).toHaveLength(4);
    file.questions.forEach((q, k) => {
      expect(q.id).toBe(`${id}-q${k + 1}`);
      expect(q.display).toBe(`${displayNumber(id)}.${k + 1}`);
      expect(q.kind).toBe(k === 3 ? 'assignment' : 'practice');
      expect(chapterOf(id).db).toContain(q.db);
      expect(q.examples).toHaveLength(3);
      expect(q.hints.length).toBeGreaterThanOrEqual(2);
      expect(q.tutorial.answer).toBe(q.solution);
      expect(q.orderMatters).toBe(/\bORDER\s+BY\b/i.test(q.solution));
      for (const t of q.tables) expect(new RegExp(`\\b${t}\\b`).test(q.solution), `${q.id} ${t}`).toBe(true);
      expect(q.starter).not.toBe(q.solution);
      expect(q.mistake.sql).not.toBe(q.solution);
    });
    expect(file.questions.slice(0, 3).map((q) => q.level).sort()).toEqual(['Easy', 'Hard', 'Medium']);
  });
});
