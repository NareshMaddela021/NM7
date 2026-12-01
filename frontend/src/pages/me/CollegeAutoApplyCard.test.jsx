// The college default: the student's card (never on for them; one tap with the consent words) and the coordinator's
// counts-only progress section, in English, Telugu and Hindi.
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { CollegeAutoApplyView } from './CollegeAutoApplyCard';
import { CollegeAutoApplyView as ProgressView } from '../org/CollegeAutoApply';
import { CA_STRINGS, splitRoles } from './collegeAutoStrings';

const base = {
  show: true, college: 'JNTU Anantapur', mode: 'approve', consented: false, on: false, roles: [],
  consentText: 'Nm7 may apply for me within my rules.', gate: { ok: true, score: 90, need: 60 }, skills: { v2: true, passed: 0 },
};
const draw = (d, extra = {}) => renderToStaticMarkup(<MemoryRouter><CollegeAutoApplyView d={d} {...extra} /></MemoryRouter>);

describe('college default: the student card', () => {
  it('shows nothing when hidden (launch switch, not a college, default off)', () => {
    expect(draw({ show: false })).toBe('');
    expect(draw(null)).toBe('');
  });
  it('not consented: the consent words and one button, disabled until roles are typed', () => {
    const out = draw(base);
    expect(out).toContain('Auto Apply from JNTU Anantapur');
    expect(out).toContain('Nm7 may apply for me within my rules.');
    expect(out).toMatch(/<button[^>]*disabled=""[^>]*>Turn on Auto Apply \(you approve each\)<\/button>/);
    expect(out).not.toContain('type="checkbox"'); // nothing ticked for them
    const typed = draw(base, { roles: 'Data analyst' });
    expect(typed).not.toMatch(/disabled=""[^>]*>Turn on Auto Apply/);
  });
  it('roles saved: one tap, no roles field', () => {
    const out = draw({ ...base, roles: ['SQL'] });
    expect(out).not.toContain('data-testid="ca-roles"');
    expect(out).not.toMatch(/disabled=""[^>]*>Turn on Auto Apply/);
  });
  it('low resume score: fix first, no button', () => {
    const out = draw({ ...base, gate: { ok: false, score: 40, need: 60 } });
    expect(out).toContain('scores 40');
    expect(out).not.toContain('ca-turn-on');
  });
  it('on: approve each; skill checks passed', () => {
    const out = draw({ ...base, consented: true, on: true, skills: { passed: 2 } });
    expect(out).toContain('Auto Apply is on');
    expect(out).toContain('Skill checks passed: 2');
    expect(out).not.toContain('ca-turn-on');
  });
  it('Telugu and Hindi', () => {
    expect(draw(base, { lang: 'te' })).toContain(CA_STRINGS.te['ca.turnOn']);
    expect(draw(base, { lang: 'hi' })).toContain(CA_STRINGS.hi['ca.turnOn']);
  });
  it('every key in all three languages', () => {
    const en = Object.keys(CA_STRINGS.en).sort();
    expect(Object.keys(CA_STRINGS.te).sort()).toEqual(en);
    expect(Object.keys(CA_STRINGS.hi).sort()).toEqual(en);
  });
  it('splits roles', () => {
    expect(splitRoles(' Data analyst, , Java ')).toEqual(['Data analyst', 'Java']);
  });
});

describe('college default: the coordinator section', () => {
  const d = {
    available: true, on: true, canChange: false, launched: false,
    totals: { students: 2, profileDone: 1, consented: 1, kitsReady: 1, sent: 2, skillPassed: 1 },
    batches: [{ id: 'g1', name: 'B.Tech 2026', students: 2, profileDone: 1, consented: 1, kitsReady: 1, sent: 2, skillPassed: 1 }],
    students: [{ id: 'm1', name: 'Asha Rao', roll: '21A01', group: 'B.Tech 2026', profileDone: true, consented: true, kitsReady: 1, sent: 1, skillPassed: 0 }],
  };
  it('batches and students, counts only; coordinators can’t change the default', () => {
    const out = renderToStaticMarkup(<ProgressView d={d} />);
    expect(out).toContain('B.Tech 2026');
    expect(out).toContain('Asha Rao');
    expect(out).toContain('Only your organization’s Owner can change this.');
    expect(out).toMatch(/data-testid="cp-default"[^>]*disabled=""|disabled=""[^>]*data-testid="cp-default"/);
    expect(out).toContain('still being tested');
  });
  it('Free plan: the upgrade note', () => {
    expect(renderToStaticMarkup(<ProgressView d={{ available: false }} />)).toContain('Drive and Campus plans');
  });
});
