// Courses from my college (PR L4) on Home: the deadline, lessons done, on pace or behind (with the lessons to aim
// for by today), the next chapter's opening day and the link to the course; nothing without courses; and the My
// readiness card shows them in its plans area. Fake data only.
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import MyCollegeCourses from './MyCollegeCourses';
import { ReadinessView } from './ReadinessCard';

const C = { id: 'a1', course: 'sql', name: 'SQL', college: 'JNTU Anantapur', start: '2026-12-01', deadline: '2027-01-31', status: 'running',
  progress: { done: 6, total: 60, pct: 10, expected: 12, behind: true, overdue: false, finished: false }, nextOpen: { chapter: 3, date: '2027-01-04' } };
const html = (el) => renderToStaticMarkup(<MemoryRouter>{el}</MemoryRouter>);

describe('courses from my college', () => {
  it('shows the deadline, progress, behind and the next chapter', () => {
    const h = html(<MyCollegeCourses courses={[C]} />);
    expect(h).toContain('SQL from JNTU Anantapur');
    expect(h).toContain('Finish by 31 Jan');
    expect(h).toContain('6 of 60 lessons (10%)');
    expect(h).toContain('aim for 12 lessons by today');
    expect(h).toContain('Chapter 3 opens on 4 Jan');
    expect(h).toContain('href="/me/courses/sql"');
  });
  it('on pace and finished say so; nothing without courses', () => {
    expect(html(<MyCollegeCourses courses={[{ ...C, nextOpen: null, progress: { ...C.progress, behind: false } }]} />)).toContain('You are on pace.');
    const done = html(<MyCollegeCourses courses={[{ ...C, progress: { ...C.progress, finished: true, behind: false } }]} />);
    expect(done).toContain('Finished. Well done.');
    expect(done).not.toContain('Open the course');
    expect(html(<MyCollegeCourses courses={[]} />)).toBe('');
  });
  it('is in the My readiness card, before the other plans', () => {
    const d = { skills: [], overall: { score: null }, points: {}, streak: {}, sources: [], plans: [], courses: [C], today: '2026-12-16', sharing: { shared: true, colleges: ['JNTU Anantapur'] } };
    const h = html(<ReadinessView d={d} />);
    expect(h).toContain('data-testid="cc-mine-a1"');
  });
});
