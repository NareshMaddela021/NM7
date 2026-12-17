// "My readiness" (Plan C): the student's own card shows the five scores, Overall, points, streak and where points came
// from, "Not enough data yet" where a skill has too little activity, whether the college can see it, and the plans area.
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { ReadinessView } from './ReadinessCard';
import { RD_STRINGS } from './readinessStrings';

const skill = (key, name, score, label) => ({ key, name, score, band: score == null ? 'no_data' : 'x', label });
const base = {
  skills: [
    skill('aptitude', 'Aptitude', 82, 'Placement ready'),
    skill('coding', 'Coding', 64, 'On track'),
    skill('sql', 'SQL', null, 'Not enough data yet'),
    skill('resume', 'Resume', 45, 'Building up'),
    skill('interview', 'Interview', 30, 'Getting started'),
  ],
  overall: { score: 55, band: 'building', label: 'Building up' },
  points: { total: 1240, week: 85 },
  streak: { current: 1, best: 9 },
  sources: [{ source: 'coding', points: 700 }, { source: 'mcq', points: 540 }, { source: 'mock', points: 0 }],
  sharing: { shared: true, colleges: ['JNTU Anantapur'] },
  plans: [],
};
const draw = (d, lang) => renderToStaticMarkup(<MemoryRouter><ReadinessView d={d} lang={lang} /></MemoryRouter>);
const text = (html) => html.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ');

describe('My readiness card', () => {
  it('draws nothing without data', () => {
    expect(draw(null)).toBe('');
    expect(draw({})).toBe('');
  });

  it('shows the five scores, Overall, points, streak and where points came from', () => {
    const out = draw(base);
    const t = text(out);
    expect(t).toContain('Placement readiness');
    expect(out).toMatch(/data-testid="rd-overall"[^>]*>.*?>55<.*?Building up/);
    for (const [k, v] of [['aptitude', 82], ['coding', 64], ['resume', 45], ['interview', 30]]) {
      expect(out).toMatch(new RegExp(`data-testid="rd-${k}"[^>]*>.*?>${v}<`));
    }
    expect(t).toContain('Placement ready');
    expect(t).toContain('On track');
    expect(t).toContain('Getting started');
    expect(t).toContain('75 and above Placement ready, 60 to 74 On track, 40 to 59 Building up, below 40 Getting started');
    expect(out).toContain('data-testid="rd-points">1240<');
    expect(out).toContain('data-testid="rd-week">85<');
    expect(out).toContain('data-testid="rd-streak">1 day<');
    expect(t).toContain('Where your points came from');
    expect(t).toContain('Coding 700');
    expect(t).toContain('Aptitude and technical MCQs 540');
    expect(t).not.toContain('Mock tests'); // no points from it: left out
  });

  it('says Not enough data yet where a skill has too little activity, and for Overall', () => {
    const out = draw({ ...base, overall: { score: null, band: 'no_data', label: 'Not enough data yet' } });
    expect(out).toMatch(/data-testid="rd-sql" data-band="no_data"[^>]*>.*?>-<.*?Not enough data yet/);
    expect(out).toMatch(/data-testid="rd-overall" data-band="no_data"/);
    expect(text(out)).toContain('Practise a little more in this area');
  });

  it('says the college sees it only because the student chose to share', () => {
    expect(text(draw(base))).toContain('Your college sees this because you chose to share: JNTU Anantapur.');
    const off = text(draw({ ...base, sharing: { shared: false, colleges: [] } }));
    expect(off).toContain('Your college cannot see this.');
    expect(off).not.toContain('chose to share');
  });

  it('has the plans area, empty until the college assigns something', () => {
    const out = draw(base);
    expect(out).toContain('data-testid="rd-plans"');
    expect(text(out)).toContain('Nothing assigned yet.');
  });

  it('streak in days, no points yet, and English for the hidden languages', () => {
    const t = text(draw({ ...base, streak: { current: 4 }, sources: [] }));
    expect(t).toContain('4 days');
    expect(t).toContain('No points yet.');
    expect(text(draw(base, 'te'))).toContain('Placement readiness'); // Telugu and Hindi fall back to English for now
    expect(Object.keys(RD_STRINGS.te)).toEqual([]);
  });

  it('uses supportive words only', () => {
    const t = text(draw(base)).toLowerCase();
    for (const harsh of ['fail', 'reject', 'poor', 'weak', 'not ready']) expect(t).not.toContain(harsh);
  });
});
