import { describe, expect, it } from 'vitest';
import { normalizeProfile } from '../../lib/jobProfile';
import { blankResume } from '../../lib/customerStore';
import { applyFill, planFill, profileIsEmpty } from './fillAll';

const p = normalizeProfile({
  personal: { name: 'Kiran Rao', headline: 'Data Analyst', email: 'k@example.com', phone: '98765 43210', location: 'Pune' },
  edu: [{ institution: 'Anna University', degree: 'B.Tech' }, { institution: 'KV School', degree: '12th' }],
  proj: [{ title: 'Apollo Tracker' }, { title: 'Hidden Project', off: true }],
  skillGroups: [{ id: 'core', label: 'Core', value: 'Python, SQL, Excel' }],
  hobbies: 'Chess\nCycling',
  offLines: { hobbies: ['Cycling'] },
  summaries: [{ id: 's1', name: 'Main', text: 'Analyst summary' }],
});
const rows = (plan) => Object.fromEntries(plan.map((r) => [r.id, r.text]));

describe('Fill the whole resume from the Job Profile', () => {
  const d = { ...blankResume({ name: 'Kiran Rao' }), proj: [{ title: 'Own project' }], skillGroups: [{ id: 'core', label: 'Core', value: 'SQL' }], summary: 'My own words' };

  it('empty sections only (default): sections with content are left alone', () => {
    const plan = planFill(d, p);
    expect(rows(plan)).toEqual({ personal: 'headline, email, phone, city', edu: '2 entries', hobbies: '1 line' });
  });
  it('add to every section: only what is new, never replacing; switched-off entries left out', () => {
    const plan = planFill(d, p, 'add');
    expect(rows(plan)).toEqual({ personal: 'headline, email, phone, city', edu: '2 entries', proj: '1 entry', skills: '2', hobbies: '1 line' });
    const out = applyFill(d, plan, plan.map((r) => r.id), p);
    expect(out.proj.map((x) => x.title)).toEqual(['Own project', 'Apollo Tracker']); // not "Hidden Project"
    expect(out.summary).toBe('My own words'); // never replaced
    expect(out.skillGroups[0].value).toBe('SQL, Python, Excel'); // no duplicate SQL
    expect(out.hobbies).toBe('Chess'); // Cycling is switched off in the profile
    expect(out.personal.name).toBe('Kiran Rao');
    expect(out.personal.location).toBe('Pune');
    expect(out.edu.map((x) => x.institution)).toEqual(['Anna University', 'KV School']);
    expect(planFill(out, p, 'add')).toEqual([]); // filling again adds nothing twice
  });
  it('only the ticked sections; d itself is untouched (undo restores it)', () => {
    const plan = planFill(d, p, 'add');
    const before = structuredClone(d);
    const out = applyFill(d, plan, ['edu'], p);
    expect(out.edu).toHaveLength(2);
    expect(out.personal.location || '').toBe(d.personal.location || '');
    expect(d).toEqual(before);
  });
  it('contact details only while the resume shows Personal information', () => {
    expect(planFill({ ...d, hidden: { ...d.hidden, personal: true } }, p).map((r) => r.id)).not.toContain('personal');
  });
  it('an empty Job Profile says so', () => {
    expect(profileIsEmpty(normalizeProfile({ personal: { name: 'A', email: 'a@example.com' } }))).toBe(true);
    expect(profileIsEmpty(p)).toBe(false);
  });
});
