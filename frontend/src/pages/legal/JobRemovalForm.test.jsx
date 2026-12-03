// "Request removal of this job" also covers the company's logo and About text (company logos step 5): the person
// picks the job, the logo and About text, or both; the job alone stays the default.
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import JobRemovalForm from './JobRemovalForm';

describe('job removal form', () => {
  it('asks what to remove, with the job as the default', () => {
    const out = renderToStaticMarkup(<JobRemovalForm link="https://nm7.si/jobs/plant-engineer-1" />);
    expect(out).toContain('What should we remove?');
    expect(out).toContain('This job');
    expect(out).toContain('Our company logo and About text shown with our jobs');
    expect(out).toContain('Both');
    const radios = out.match(/<input type="radio"[^>]*>/g);
    expect(radios).toHaveLength(3);
    expect(radios.filter((r) => r.includes('checked=""'))).toEqual([radios.find((r) => r.includes('value="job"'))]);
    expect(out).toContain('value="https://nm7.si/jobs/plant-engineer-1"');
  });
});
