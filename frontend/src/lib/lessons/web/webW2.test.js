// How the web works and APIs, W2: chapters 4 to 6 are live and the Medium API practice tasks are ready on the tester.
// Every lesson, the glossary and the from-zero rule are checked for all chapters in webLessons.test.js; the right and
// wrong request of every task run against the real practice API in backend/tests/test_practice_api.py.
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import COURSE from '../../../content/courses/web/course.json';
import MEDIUM from '../../../content/courses/web/practice/medium.json';
import { termsOf } from './glossary';
import { METHODS, PRACTICE_HOST } from './tester';

const DIR = join(__dirname, '../../../content/courses/web');
const W2 = COURSE.chapters.slice(4, 7).flatMap((c) => c.lessons.map((l) => l.id));
const lesson = (id) => JSON.parse(readFileSync(join(DIR, `lessons/${id}.json`), 'utf8'));

describe('W2: chapters 4 to 6', () => {
  it('has all 14 lessons live, each teaching new words', () => {
    expect(W2).toHaveLength(14);
    for (const id of W2) {
      const l = lesson(id);
      expect(l.id).toBe(id);
      expect(termsOf(id).length, id).toBeGreaterThan(0);
    }
  });
  it('links Medium tasks from every lesson and every linked task exists', () => {
    const ids = new Set(MEDIUM.tasks.map((t) => t.id));
    for (const id of W2) {
      const l = lesson(id);
      expect(l.practice.some((p) => p.startsWith('api-m')), id).toBe(true);
      l.practice.filter((p) => p.startsWith('api-m')).forEach((p) => expect(ids.has(p), p).toBe(true));
    }
  });
  it('keeps the practice password pretend and the data fake', () => {
    for (const id of W2) {
      const text = JSON.stringify(lesson(id));
      for (const m of text.match(/[\w.+-]+@[\w-]+(\.[\w-]+)+/g) || []) expect(m, id).toMatch(/@example\.test$/);
      for (const m of text.match(/"password\\?": ?\\?"([^"\\]*)/g) || []) expect(m.toLowerCase(), id).toMatch(/practice-pass/);
    }
  });
});

describe('the Medium API practice tasks', () => {
  it('has about a third of the bank, numbered api-m1 up, each ready on the tester', () => {
    expect(MEDIUM.level).toBe('medium');
    expect(MEDIUM.tasks.length).toBeGreaterThanOrEqual(30);
    MEDIUM.tasks.forEach((t, k) => {
      expect(t.id).toBe(`api-m${k + 1}`);
      expect(t.title && t.task && t.hint).toBeTruthy();
      expect(METHODS).toContain(t.start.method);
      expect(t.start.url.startsWith(`https://${PRACTICE_HOST}/api`)).toBe(true);
      expect(Array.isArray(t.start.headers) && typeof t.start.body === 'string').toBe(true);
      (t.hints || []).forEach((h) => { expect(Object.keys(h.when).length).toBeGreaterThan(0); expect(h.text.length).toBeGreaterThan(10); });
      expect('check' in t || 'solution' in t || 'wrong' in t).toBe(false); // the answer stays on the server
    });
    expect(new Set(MEDIUM.tasks.map((t) => t.title)).size).toBe(MEDIUM.tasks.length);
  });
});
