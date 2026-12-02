import { describe, expect, it } from 'vitest';
import { answered, jobQueries, nextRole, nextStep, orderJobs, prevStep, resumeStep, stepsFor, withAnswer } from './quickStart';

describe('quick start steps', () => {
  it('job seeker: the one screen\'s five questions (Batch P1a), the same for a fresher', () => {
    expect(stepsFor('jobseeker', {})).toEqual(['resume', 'roles', 'city', 'pay', 'style']);
    expect(stepsFor('jobseeker', { experience: 'fresher' })).toEqual(['resume', 'roles', 'city', 'pay', 'style']);
  });
  it('student: the under-18 step only where Vetting Trust is on', () => {
    expect(stepsFor('student', {}, { trust: false })).toEqual(['college', 'course', 'looking', 'faster']);
    expect(stepsFor('student', {}, { trust: true })).toEqual(['college', 'course', 'looking', 'age', 'faster']);
  });
  it('expert: expertise, years, services, fill faster', () => {
    expect(stepsFor('expert', {})).toEqual(['expertise', 'years', 'services', 'faster']);
  });
  it('answered: lists need an item, a city or Remote counts, the age step needs a result', () => {
    expect(answered('city', { remote: true })).toBe(true);
    expect(answered('city', { cities: [] })).toBe(false);
    expect(answered('looking', { looking: ['internship'] })).toBe(true);
    expect(answered('age', { age: 'minor' })).toBe(false);
    expect(answered('age', { age: 'parent_asked' })).toBe(true);
    expect(answered('job', { job: 'Driver' })).toBe(true);
    expect(answered('resume', { linkedin: 'https://linkedin.com/in/a' })).toBe(true);
    expect(answered('roles', { roles: [] })).toBe(false);
    expect(answered('pay', { notice: '30_days' })).toBe(true);
    expect(answered('style', { relocate: false })).toBe(true);
  });
});

describe('resume and next', () => {
  const steps = stepsFor('jobseeker', {});
  it('starts at the first question and picks up at the saved step', () => {
    expect(resumeStep(steps, {}, [], null, false)).toBe('resume');
    expect(resumeStep(steps, { roles: ['Driver'] }, [], 'city', false)).toBe('city');
  });
  it('passes steps already answered from existing data, and skipped ones', () => {
    expect(resumeStep(steps, { faster: 'used', job: 'Nurse', cities: ['Chennai'] }, [], null, false)).toBe('pay');
    expect(resumeStep(steps, { resume: 'uploaded' }, ['roles', 'city'], null, false)).toBe('pay');
  });
  it('everything answered: straight to the results; done stays done', () => {
    expect(resumeStep(steps, { resume: 'uploaded', roles: ['a'], remote: true, notice: '15_days', style: 'remote' }, [], null, false)).toBe('results');
    expect(resumeStep(steps, {}, [], 'resume', true)).toBe('results');
  });
  it('"Change my answers" goes through every step from the first', () => {
    const ex = stepsFor('expert', {});
    expect(resumeStep(ex, { expertise: ['Sales'] }, [], 'faster', true, true)).toBe('expertise');
    expect(nextStep(ex, { expertise: ['Sales'], years: '1_3' }, [], 'expertise', true)).toBe('years');
    expect(nextStep(ex, {}, [], 'faster', true)).toBe('results');
  });
  it('next passes answered and skipped steps; back goes one step back', () => {
    const ex = stepsFor('expert', {});
    expect(nextStep(ex, { years: '1_3' }, ['services'], 'expertise')).toBe('faster');
    expect(nextStep(ex, {}, [], 'faster')).toBe('results');
    expect(prevStep(ex, 'years')).toBe('expertise');
    expect(prevStep(ex, 'expertise')).toBe(null);
  });
  it('withAnswer clears with null or an empty list', () => {
    expect(withAnswer({ job: 'a', cities: ['Pune'] }, { cities: [], remote: true })).toEqual({ job: 'a', remote: true });
    expect(withAnswer({ job: 'a' }, { job: null })).toEqual({});
  });
});

describe('results', () => {
  it('job board searches go from the closest match to the widest', () => {
    const q = jobQueries({ job: 'Data analyst', cities: ['Pune', 'Delhi'], experience: 'fresher' });
    expect(q[0]).toEqual({ q: 'Data analyst', experience: 'fresher,0_1', places: ['Pune', 'Delhi'], level: 'fresher' });
    expect(q[1]).toEqual({ q: 'Data analyst', experience: 'internship,fresher,0_1,1_3,not_stated', places: ['Pune', 'Delhi'], level: 'fresher' });
    expect(q.at(-1)).toEqual({ q: '', experience: 'fresher,0_1', places: [''], level: 'fresher' });
    expect(jobQueries({ remote: true })[0].places).toEqual(['remote']);
    // Batch B: 1-3 years never widens to every level, only to the ones next to it, and every try keeps the level
    const mid = jobQueries({ job: 'Data analyst', cities: ['Pune'], experience: '1_3' });
    expect(mid.map((t) => t.experience)).not.toContain('');
    expect(mid[1].experience).toBe('0_1,1_3,3_5,not_stated');
    expect(mid.every((t) => t.level === '1_3')).toBe(true);
    expect(new Set(jobQueries({}).map((x) => JSON.stringify(x))).size).toBe(jobQueries({}).length);
    expect(jobQueries({ roles: ['BI developer', 'Analyst'], job: 'Old' })[0].q).toBe('BI developer'); // the first target role
    // 1 Dec: the one-screen onboarding asks no experience: the server works the level out ('me') on every try
    const asha = jobQueries({ roles: ['Junior Data Analyst'], cities: ['Hyderabad'] });
    expect(asha.every((t) => t.level === 'me')).toBe(true);
  });
  it('jobs at the person\u2019s own level come first, then the best match', () => {
    const items = [
      { id: 'senior-ish', levelRank: 2, match: { score: 95 } },
      { id: 'unsaid', levelRank: 1, match: { score: 90 } },
      { id: 'intern', levelRank: 0, match: { score: 60 } },
      { id: 'fresher', levelRank: 0, match: { score: 70 } },
      { id: 'old', match: { score: 80 } },
    ];
    expect(orderJobs(items).map((j) => j.id)).toEqual(['fresher', 'intern', 'unsaid', 'old', 'senior-ish']);
  });
  it('the next role to set up, in the picker’s order', () => {
    const all = { roles: ['jobseeker', 'student', 'expert'], setup: { jobseeker: { done: true }, student: { done: false }, expert: { done: false } } };
    expect(nextRole(all, 'jobseeker')).toBe('student');
    expect(nextRole(all, 'student')).toBe('expert');
    expect(nextRole({ roles: ['jobseeker'], setup: { jobseeker: { done: true } } }, 'jobseeker')).toBe(null);
  });
});
