// Admin -> Jobs -> Data quality, 29 Nov: the dry run's 20 biggest experience changes (job, company link, old and new
// level, where the old level came from, the sentence the new one was read from).
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { Biggest, NotWritten } from './JobQuality';

const ROW = { id: 'j1', slug: 'relationship-manager-bajaj', title: 'Relationship Manager', company: 'Bajaj Finance', applyUrl: 'https://careers.bajaj.example/1',
  before: '8_12', after: '1_3', jump: 7, from: 'collector guess (from the title)', sentence: 'Candidates need 1-3 years of experience in sales.' };

describe('Data quality: biggest experience changes', () => {
  it('shows each jump with its source and sentence', () => {
    const html = renderToStaticMarkup(<Biggest rows={[ROW, { ...ROW, id: 'j2', sentence: '', applyUrl: '' }]} />);
    for (const t of ['Biggest experience changes (2)', 'Relationship Manager', 'Bajaj Finance', 'href="/jobs/relationship-manager-bajaj"',
      'href="https://careers.bajaj.example/1"', '8–12 years', '1–3 years', 'collector guess (from the title)', 'Candidates need 1-3 years of experience in sales.']) expect(html).toContain(t);
    expect(html.match(/data-testid="dq-big-row"/g)).toHaveLength(2);
  });
  it('shows nothing when there are no jumps', () => {
    expect(renderToStaticMarkup(<Biggest rows={[]} />)).toBe('');
    expect(renderToStaticMarkup(<Biggest />)).toBe('');
  });
});

describe('Data quality: jobs Apply could not write', () => {
  it('lists them with the reason', () => {
    const html = renderToStaticMarkup(<NotWritten r={{ failed: 2, failures: [{ id: 'job_a1', why: 'Cannot create field' }] }} />);
    for (const t of ['Not written: 2 jobs', 'job_a1', 'Cannot create field', 'role="alert"']) expect(html).toContain(t);
  });
  it('shows nothing when every job was written', () => {
    expect(renderToStaticMarkup(<NotWritten r={{ failed: 0, failures: [] }} />)).toBe('');
    expect(renderToStaticMarkup(<NotWritten r={{}} />)).toBe('');
  });
});
