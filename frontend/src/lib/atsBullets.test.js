// The ATS check with no bullets, some bullets, and every bullet with a number.
import { describe, expect, it } from 'vitest';
import { atsScore, BULLETS_TODO } from './atsScore';
import { sectionFor } from '../pages/me/atsUpload';

const base = { personal: { name: 'Ravi Kumar', email: 'ravi@example.com', phone: '+91 90000 00000' }, summary: '', skillGroups: [], edu: [] };
const withProject = (lines) => ({ ...base, proj: [{ title: 'Attendance app', description: lines.join('\n') }] });
const labels = (r) => r.checks.map((c) => c.label);

describe('ATS check and bullets', () => {
  it('no bullets: both bullet checks are left out of the score and the count, one "add bullets" item instead', () => {
    const r = atsScore(withProject([]));
    expect(labels(r)).not.toContain('Results with numbers');
    expect(labels(r)).not.toContain('Bullets start with strong action verbs');
    expect(r.checks).toHaveLength(8); // "X of 8 checks", not 10
    expect(JSON.stringify(r)).not.toMatch(/0 of 0 bullets/);
    expect(r.todo.map((t) => t.label)).toEqual([BULLETS_TODO]);
    expect(sectionFor(BULLETS_TODO)).toBe('proj'); // its Fix button opens the Project section
  });
  it('some bullets: both checks are scored, no "add bullets" item', () => {
    const r = atsScore(withProject(['Built a web app for attendance used by 3 classes.', 'Wrote the login page and the report screen.', 'Presented the project in the final year review.']));
    expect(r.checks).toHaveLength(10);
    const nums = r.checks.find((c) => c.label === 'Results with numbers');
    expect(nums.ok).toBe(false); expect(nums.tip).toMatch(/^1 of 3 bullets/);
    expect(r.todo).toEqual([]);
  });
  it('every bullet has a number: "Results with numbers" passes, and the score is higher than with none', () => {
    const r = atsScore(withProject(['Built a web app used by 120 students in 3 classes.', 'Cut report time from 10 minutes to 2 minutes.']));
    expect(r.checks.find((c) => c.label === 'Results with numbers').ok).toBe(true);
    expect(r.todo).toEqual([]);
    expect(r.score).toBeGreaterThan(atsScore(withProject(['Built a web app for attendance in our college.', 'Wrote the login page and the report screen.'])).score);
  });
});
