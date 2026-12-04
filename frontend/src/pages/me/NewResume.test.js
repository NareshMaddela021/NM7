import { describe, expect, it } from 'vitest';
import { startOptions } from '../builder/StartCards';
import { newResumeFor } from './NewResume';
import { normalizeProfile, profileHasData } from '../../lib/jobProfile';

const keys = (o) => o.map(([k]) => k);

describe('New resume: how do you want to start?', () => {
  it('lists the options in order; Job Profile first only with a profile, Copy only with a resume', () => {
    expect(keys(startOptions({ profilePct: 60, canCopy: true }))).toEqual(['profile', 'scratch', 'ready', 'linkedin', 'resume', 'photos', 'copy']);
    expect(keys(startOptions({ canCopy: false }))).toEqual(['scratch', 'ready', 'linkedin', 'resume', 'photos']);
    expect(startOptions({}).find(([k]) => k === 'scratch')[1]).toBe(true); // recommended when there is no profile
    expect(startOptions({ profilePct: 60 }).find(([k]) => k === 'profile')[1]).toBe(true);
  });
  it('a profile with only contact details does not count as having data', () => {
    expect(profileHasData(normalizeProfile({ personal: { name: 'Asha', email: 'a@example.com' } }))).toBe(false);
    expect(profileHasData(normalizeProfile({ personal: { name: 'Asha', headline: 'Data analyst' } }))).toBe(true);
    expect(profileHasData(normalizeProfile({ proj: [{ title: 'Sales dashboard' }] }))).toBe(true);
  });
  it('makes the new resume from the pick; the copied one is not changed', () => {
    const p = normalizeProfile({ personal: { name: 'Asha', headline: 'Data analyst' }, proj: [{ title: 'Sales dashboard' }] });
    const fromProfile = newResumeFor('profile', { profile: p });
    expect(fromProfile.data.proj.map((x) => x.title)).toEqual(['Sales dashboard']);
    expect(fromProfile.name).toBe('Data analyst · from Job Profile');
    const blank = newResumeFor('scratch', { account: { name: 'Asha' } });
    expect(blank.name).toBe('New resume');
    expect(blank.data.personal.name).toBe('Asha');
    const src = { name: 'Analyst', data: { personal: { name: 'Asha' } } };
    expect(newResumeFor('copy', { source: src })).toEqual({ name: 'Analyst (copy)', data: src.data });
    expect(newResumeFor('linkedin')).toBe(null); // imports: the builder makes it
  });
});
