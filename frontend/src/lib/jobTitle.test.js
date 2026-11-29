import { describe, expect, it } from 'vitest';
import { jobTitle } from './jobTitle';

describe('jobTitle', () => {
  it('shows the clean title when there is one, else the title', () => {
    expect(jobTitle({ title: 'Data Engineer Bengaluru', displayTitle: 'Data Engineer' })).toBe('Data Engineer');
    expect(jobTitle({ title: 'Data Engineer Bengaluru', display_title: 'Data Engineer' })).toBe('Data Engineer');
    expect(jobTitle({ title: 'Staff Nurse' })).toBe('Staff Nurse');
    expect(jobTitle({ title: 'Staff Nurse', displayTitle: '' })).toBe('Staff Nurse');
    expect(jobTitle(null)).toBe('');
  });
});
