// Profile import (Integrations, step E2): the LinkedIn profile PDF (the same "Save to PDF" layout as the e2e fixture)
// and Naukri files (plain text and the HTML ".doc" Naukri gives) are read in the browser into the import fields. Phone
// numbers and email addresses are never part of them.
import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import { linkedinPdf } from '../../e2e-live/linkedinPdf.mjs';
import { readPdf } from './import/pdfRead';
import { isLinkedInPdf, parseLinkedIn } from './import/linkedin';
import { finish } from './import/shared';
import { binaryDocText, fileText, htmlText, naukriText, parseNaukriText, rtfText } from './import/naukri';
import { changeText, importFields, skillsOf, tickedAtFirst } from './profileImport';

const fixture = (name) => readFileSync(new URL(`./import/fixtures/${name}`, import.meta.url));
const PRIVATE = /98765|91234|@example\.com/;

describe('LinkedIn profile PDF -> import fields', () => {
  it('reads the e2e fixture with the LinkedIn reader: headline, skills, role, education, certificate; no contact', async () => {
    const pdfjs = await import('pdfjs-dist/legacy/build/pdf.mjs');
    const buf = await linkedinPdf({ name: 'Ravi Kumar', headline: 'Student at JNTU Hyderabad' });
    const r = await readPdf(pdfjs, new Uint8Array(buf));
    expect(isLinkedInPdf(r)).toBe(true);
    const R = parseLinkedIn(r);
    finish(R, { pages: r.pages.length });
    await r.doc.destroy();
    const f = importFields(R.data);
    expect(f.headline).toBe('Student at JNTU Hyderabad');
    expect(f.location).toMatch(/Hyderabad/);
    expect(f.summary).toMatch(/final year student/);
    expect(f.skills).toEqual(expect.arrayContaining(['SQL', 'Python', 'Communication']));
    expect(f.exp[0]).toMatchObject({ company: 'Acme Analytics', role: 'Data Intern' });
    expect(f.edu[0].institution).toBe('JNTU Hyderabad');
    expect(f.certs.map((c) => c.name)).toContain('Google Data Analytics');
    expect(JSON.stringify(f)).not.toMatch(PRIVATE);
    expect(f).not.toHaveProperty('personal');
  });
});

describe('Naukri profile files -> import fields', () => {
  const expectKiran = (f) => {
    expect(f.headline).toBe('Data Analyst with 2 years in SQL, Power BI and Excel reporting');
    expect(f.skills).toEqual(expect.arrayContaining(['SQL', 'Power BI', 'Python']));
    expect(f.exp[0].company).toMatch(/Brightpath Retail/);
    expect(f.exp[0].role).toBe('Data Analyst');
    expect(f.exp[0].description).toMatch(/weekly sales dashboards/);
    expect(f.edu[0].institution).toMatch(/Lakeview Institute of Technology/);
    expect(JSON.stringify(f)).not.toMatch(PRIVATE);
    expect(JSON.stringify(f)).not.toMatch(/Naukri\.com/);
  };

  it('a plain text export', () => {
    const R = parseNaukriText(fileText(fixture('naukri-profile.txt')));
    expectKiran(importFields(R.data));
  });

  it('the ".doc" Naukri gives, which is really a web page', () => {
    const text = fileText(fixture('naukri-profile.doc'));
    expect(text).not.toMatch(/<p>|&nbsp;/);
    expectKiran(importFields(parseNaukriText(text).data));
  });

  it('the "Resume Headline" on the same line, RTF, and an old binary Word file', () => {
    expect(naukriText('Resume Headline: Java developer\nKey Skills\nJava').headline).toBe('Java developer');
    expect(rtfText('{\\rtf1\\ansi{\\fonttbl{\\f0 Arial;}}\\f0 Key Skills\\par SQL, Excel\\par}')).toBe('Key Skills\nSQL, Excel');
    expect(fileText(new TextEncoder().encode('{\\rtf1 Key Skills\\par SQL}'))).toBe('Key Skills\nSQL');
    expect(htmlText('<p>A &amp; B</p><p>C&#39;s</p>')).toBe("A & B\nC's");
    const words = 'Key Skills\rSQL, Power BI, Excel\r';
    const ole = new Uint8Array(512 + words.length * 2);
    ole.set([0xd0, 0xcf, 0x11, 0xe0, 0xa1, 0xb1, 0x1a, 0xe1]);
    for (let i = 0; i < words.length; i++) ole[512 + i * 2] = words.charCodeAt(i);
    expect(binaryDocText(ole)).toMatch(/Key Skills\s+SQL, Power BI, Excel/);
    expect(fileText(ole)).toMatch(/SQL, Power BI, Excel/);
  });
});

describe('the preview helpers', () => {
  it('lists skills once, says what each change does, and ticks only additions and empty fields at first', () => {
    expect(skillsOf({ skillGroups: [{ value: 'SQL, Excel' }, { value: 'sql, Python' }] })).toEqual(['SQL', 'Excel', 'Python']);
    const changes = [
      { key: 'headline', kind: 'set', current: 'Old', proposed: 'New', replaces: true },
      { key: 'location', kind: 'set', current: '', proposed: 'Hyderabad', replaces: false },
      { key: 'skills', kind: 'add', items: ['Go', 'Rust'] },
      { key: 'exp', kind: 'add', items: [{ role: 'Intern', company: 'Acme' }] },
    ];
    expect(tickedAtFirst(changes)).toEqual(['location', 'skills', 'exp']);
    expect(changeText(changes[0])).toBe('Change to: New');
    expect(changeText(changes[2])).toBe('Add 2 skills: Go, Rust');
    expect(changeText(changes[3])).toBe('Add 1: Intern at Acme');
  });
});
