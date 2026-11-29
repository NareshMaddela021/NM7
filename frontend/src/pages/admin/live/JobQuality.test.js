import { describe, expect, it } from 'vitest';
import { BANDS, moveText, sampleDiff } from './JobQuality';

describe('Admin > Jobs > Data quality', () => {
  it('names the work type moves and the bands', () => {
    expect(moveText('remote->onsite')).toBe('Remote to On-site');
    expect(BANDS).toEqual(['fresher', '0-2', '2-5', '5-10', '10+', 'not stated']);
  });
  it('lists only what changed in a sample job', () => {
    const s = { before: { title: 'Area Service Engineer Hyderabad', cities: ['Kolkata'], workType: 'remote', experience: 'not_stated' },
      after: { title: 'Area Service Engineer', cities: ['Hyderabad'], workType: 'onsite', experience: 'not_stated' } };
    expect(sampleDiff(s)).toEqual([
      { field: 'title', before: 'Area Service Engineer Hyderabad', after: 'Area Service Engineer' },
      { field: 'cities', before: 'Kolkata', after: 'Hyderabad' },
      { field: 'workType', before: 'Remote', after: 'On-site' },
    ]);
  });
});
