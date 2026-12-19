// @vitest-environment happy-dom
// SQL course mode, the Cheat sheet (PLAN SQL-COURSE-FIX 14): under each query the rows it really returns on the
// lesson's database (1.5 "The top three." shows three students by cgpa, not every student), and numbers in a REAL
// column with their decimal (9.0, not 9) in the results and the sample rows.
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter } from 'react-router-dom';
import LESSON from '../../../../content/courses/sql/lessons/sql-1-4.json';
import EXTRAS from '../../../../content/courses/sql/extras/sql-1-4.json';
import ReadingScreen from './ReadingScreen';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
let host; let root;
beforeEach(() => { host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); });

const show = async (extras = EXTRAS) => {
  const item = { kind: 'lesson', part: 'cheatsheet', screen: 'reading', lessonId: LESSON.id, key: `${LESSON.id}:cheatsheet` };
  await act(async () => { root.render(<MemoryRouter><ReadingScreen item={item} order={{ chapters: [] }} lr={{ data: { lesson: LESSON, extras } }} /></MemoryRouter>); });
};

describe('course mode Cheat sheet', () => {
  it('shows under each query the rows it returns, and The top three is three rows, highest cgpa first', async () => {
    await show();
    const blocks = [...host.querySelectorAll('[data-testid="cm-cheat-result"]')];
    expect(blocks).toHaveLength(EXTRAS.cheatSheet.syntax.length);
    const top = blocks[2];
    expect(top.previousElementSibling.textContent).toBe('The top three.');
    expect(top.textContent).toContain('Result on the College database: 3 rows');
    const rows = [...top.querySelectorAll('tbody tr')].map((tr) => [...tr.children].map((td) => td.textContent));
    expect(rows).toEqual(EXTRAS.cheatSheet.syntax[2].result.rows.map(([n, c]) => [n, Number(c).toFixed(1)]));
    expect(rows.map((r) => Number(r[1]))).toEqual([9.4, 9.1, 9]);
    expect(rows[2][1]).toBe('9.0');
    // every row of a 20-row result is there, in its scrolling box
    expect(blocks[0].querySelectorAll('tbody tr')).toHaveLength(20);
  });

  it('writes 9.0, not 9, in the sample rows too', async () => {
    await show();
    const cells = [...host.querySelectorAll('[data-testid="cm-cheat-samples"] tbody td')].map((td) => td.textContent);
    expect(cells).toContain('9.0');
    expect(cells).not.toContain('9');
  });

  it('shows no result block for a query without one', async () => {
    await show({ ...EXTRAS, cheatSheet: { ...EXTRAS.cheatSheet, syntax: [{ code: 'SELECT ... FROM ...;', note: 'The shape.' }] } });
    expect(host.querySelector('[data-testid="cm-cheat-result"]')).toBeNull();
    expect(host.querySelector('pre').textContent).toBe('SELECT ... FROM ...;');
  });
});
