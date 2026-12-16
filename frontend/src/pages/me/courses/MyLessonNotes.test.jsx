// @vitest-environment happy-dom
// nm7 Courses, My notes on My progress (MyLessonNotes.jsx): every lesson note, newest first, with its course, lesson
// title and a link back; an empty list says how to add one. Fake notes only.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const notes = { list: [] };
vi.mock('../../../lib/lessons/stepStore', () => ({ loadNotes: async () => notes.list }));
const { default: MyLessonNotes } = await import('./MyLessonNotes');

let host; let root;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
const show = async () => {
  await act(async () => { root.render(<MemoryRouter><MyLessonNotes /></MemoryRouter>); });
  await act(async () => { await new Promise((r) => setTimeout(r, 0)); });
};
beforeEach(() => { host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('My lesson notes', () => {
  it('lists each note with its course, lesson and a link back', async () => {
    notes.list = [
      { lesson: 'sql-3-2', course: 'sql', text: 'Join on student_id.', updatedAt: Date.UTC(2026, 11, 10) },
      { lesson: 'sql-1-1', course: 'sql', text: 'WHERE comes before ORDER BY.', updatedAt: Date.UTC(2026, 11, 1) },
    ];
    await show();
    expect(q('pr-lesson-notes').textContent).toContain('My lesson notes');
    const one = q('pr-note-sql-3-2');
    expect(one.textContent).toContain('SQL, step by step');
    expect(one.textContent).toContain('INNER JOIN');
    expect(one.textContent).toContain('Join on student_id.');
    expect(one.querySelector('a').getAttribute('href')).toBe('/me/courses/sql/sql-3-2');
    expect([...host.querySelectorAll('[data-testid^="pr-note-"]')].map((x) => x.dataset.testid)).toEqual(['pr-note-sql-3-2', 'pr-note-sql-1-1']);
  });
  it('says how to add one when there are none', async () => {
    notes.list = [];
    await show();
    expect(q('pr-notes-none').textContent).toContain('Open a lesson');
  });
});
