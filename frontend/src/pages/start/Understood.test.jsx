// Batch P1b: "What Nm7 understood": the one sentence from the known parts only, skills grouped by years (unknown
// years shown as such, never filled in), the target pay, the Edit link back to onboarding, Telugu / Hindi.
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import SETUP from '../../i18n/setup.json';
import { UnderstoodView, payText, sentence, tsFor, yearsText } from './Understood';

const en = tsFor('en');
const full = {
  show: true, role: 'Data analyst', years: 2, target: 'Senior Data Analyst', city: 'Hyderabad', remote: false, notice: '30_days', noticeDays: 30,
  skills: [{ years: 2, skills: ['SQL', 'Power BI'] }, { years: 0, skills: ['Excel'] }, { years: null, skills: ['Tableau'] }],
  pay: { amount: 900000, unit: 'month' },
};
const view = (c, ts = en) => renderToStaticMarkup(<MemoryRouter><UnderstoodView c={c} ts={ts} onClose={() => {}} /></MemoryRouter>);

describe('the sentence', () => {
  it('reads like the example', () => {
    expect(sentence(en, full)).toBe('Data analyst with 2 years, looking for Senior Data Analyst roles in Hyderabad, can join in 30 days.');
  });
  it('leaves out what is not known, never fills it in', () => {
    expect(sentence(en, { ...full, years: null })).toBe('Data analyst, looking for Senior Data Analyst roles in Hyderabad, can join in 30 days.');
    expect(sentence(en, { role: '', years: 1, target: 'Driver', city: '', remote: true, notice: 'immediate', noticeDays: 0 })).toBe('1 year of work, looking for Driver roles (remote), can join now.');
    expect(sentence(en, { years: 0, city: 'Pune', remote: true })).toBe('Less than a year of work, in Pune or remote.');
    expect(sentence(en, { remote: true })).toBe('Open to remote work.');
    expect(sentence(en, {})).toBe('');
  });
  it('years and pay', () => {
    expect(yearsText(en, null)).toBe('');
    expect(yearsText(en, 1)).toBe('1 year');
    expect(payText(en, { amount: 25000, unit: 'month' })).toBe('₹25,000 a month');
    expect(payText(en, { amount: 8.5, unit: 'lpa' })).toBe('8.5 lakhs a year');
    expect(payText(en, null)).toBe('Not given yet');
  });
});

describe('the card', () => {
  it('shows the sentence, skills by years (unknown years last, as unknown), pay and the Edit link', () => {
    const out = view(full);
    expect(out).toContain('What Nm7 understood');
    expect(out).toContain('Data analyst with 2 years, looking for Senior Data Analyst roles in Hyderabad, can join in 30 days.');
    expect(out).toContain('Used for 2 years');
    expect(out).toContain('Used for less than a year');
    expect(out).toContain('Years not on your resume');
    expect(out.indexOf('SQL')).toBeLessThan(out.indexOf('Tableau'));
    expect(out).toContain('₹9,00,000 a month');
    expect(out).toMatch(/<a(?=[^>]*data-testid="und-edit")(?=[^>]*href="\/start\/jobseeker\?all=1")[^>]*>/);
    expect(out).toContain('data-testid="und-close"');
  });
  it('nothing known: says so instead of guessing', () => {
    const out = view({ show: true, skills: [], pay: null });
    expect(out).toContain(SETUP.en['und.empty']);
    expect(out).not.toContain('und-skills');
  });
  it('Telugu and Hindi', () => {
    for (const lang of ['te', 'hi']) {
      const out = view(full, tsFor(lang));
      expect(out).toContain(SETUP[lang]['und.title']);
      expect(out).toContain(SETUP[lang]['und.edit']);
      expect(sentence(tsFor(lang), full)).toContain('Hyderabad');
      for (const k of Object.keys(SETUP.en).filter((x) => x.startsWith('und.'))) expect(SETUP[lang][k], `${lang} ${k}`).toBeTruthy();
    }
  });
});
