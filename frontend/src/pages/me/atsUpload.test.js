import { describe, expect, it } from 'vitest';
import { importResume } from '../../lib/import/index';
import { atsScore } from '../../lib/atsScore';
import { UNREADABLE, builderLink, readUpload, resumeNameOf, savedCheckLabel, sectionFor } from './atsUpload';

const TEXT = `Kiran Rao
kiran@example.com · 98765 43210 · Pune

Summary
Data analyst who builds dashboards.

Education
B.Tech, Computer Science, Anna University 2019 - 2023

Skills
Python, SQL, Power BI, Excel

Projects
Sales dashboard
- Built a Power BI dashboard used by 40 managers`;

describe('ATS check: an uploaded resume file', () => {
  it('reads it with the import reader and scores it with the same checks', async () => {
    const up = await readUpload({ text: TEXT, name: 'kiran.pdf' }, importResume);
    expect(up.data.personal.name).toBe('Kiran Rao');
    expect(up.data.proj[0].title).toBe('Sales dashboard');
    const res = atsScore(up.data, 'We need SQL and Python');
    expect(res.checks).toHaveLength(11); // the 10 checks + the job match
    expect(res.match.found).toEqual(expect.arrayContaining(['sql', 'python'].filter((k) => res.match.keywords.includes(k))));
  });
  it('a scanned image or a locked PDF gets one plain message', async () => {
    for (const code of ['scanned', 'password', 'unreadable']) {
      const read = async () => { throw Object.assign(new Error('x'), { code }); };
      await expect(readUpload({ name: 'a.pdf' }, read)).rejects.toMatchObject({ message: UNREADABLE, code: 'no_text' });
    }
    const big = async () => { throw Object.assign(new Error('This file is over 5 MB.'), { code: 'size' }); };
    await expect(readUpload({ name: 'a.pdf' }, big)).rejects.toMatchObject({ message: 'This file is over 5 MB.', code: 'size' });
  });
  it('Fix opens the builder at the right section; saving keeps only score and file name', () => {
    expect(sectionFor('Summary of 150–450 characters')).toBe('summary');
    expect(sectionFor('8+ relevant skills')).toBe('skills');
    expect(sectionFor('Education with dates')).toBe('edu');
    expect(sectionFor('ATS-safe layout')).toBe(null);
    expect(builderLink('summary')).toBe('/me/builder?start=section&sec=summary');
    expect(builderLink(null)).toBe('/me/builder?start=templates');
    expect(resumeNameOf('Kiran CV.pdf')).toBe('Kiran CV · from my file');
    expect(savedCheckLabel('', 'Kiran CV.pdf')).toBe('Saved check · Kiran CV.pdf');
    expect(savedCheckLabel('Acme', 'x'.repeat(200)).length).toBe(120);
  });
});
