// @vitest-environment happy-dom
// Batch P1a: the job seeker's one-screen onboarding: five questions each with a "why we ask" line, the resume or
// LinkedIn link required to finish, the later questions skippable, roles up to 3, the PUT body, Telugu / Hindi.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import SETUP from '../../i18n/setup.json';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
vi.mock('../../lib/profileStore', () => ({
  useJobProfile: () => ({ loading: false, available: true, data: { personal: {}, exp: [], skillGroups: [] } }),
  setJobProfile: vi.fn(), flushJobProfile: vi.fn(async () => {}), reloadJobProfile: vi.fn(),
}));

const { default: Onboarding, finishBody, resumeWords, tsFor } = await import('./Onboarding');
const { bandOfMonths, canFinish, linkedinOk } = await import('../../lib/quickStart');

const st = (answers = {}, prefilled = []) => ({ role: 'jobseeker', answers, prefilled, skipped: [], steps: ['resume', 'roles', 'city', 'pay', 'style'] });
const user = { name: 'Asha Rao' };

describe('the one screen', () => {
  it('has the five questions, each with a one-line why we ask; only the first is needed', () => {
    const out = renderToStaticMarkup(<MemoryRouter><Onboarding st={st()} user={user} save={async () => ({})} status="" onDone={() => {}} /></MemoryRouter>);
    for (const k of ['onb.q1', 'onb.q2', 'onb.q3', 'onb.q4', 'onb.q5']) expect(out).toContain(SETUP.en[k].replace(/'/g, '&#x27;'));
    expect((out.match(/data-testid="onb-why"/g) || []).length).toBe(5);
    expect((out.match(/Why we ask:/g) || []).length).toBe(5);
    expect((out.match(/Needed to finish/g) || []).length).toBe(1);
    expect((out.match(/You can skip this/g) || []).length).toBe(4);
    expect(out).toContain('We never open or read LinkedIn');
    expect(out).toContain('Open to remote');
    expect(out).toContain('Hi Asha.');
  });

  it('Telugu and Hindi', () => {
    expect(tsFor('te')('onb.q1')).toBe(SETUP.te['onb.q1']);
    expect(tsFor('hi')('onb.finish')).toBe(SETUP.hi['onb.finish']);
    for (const lang of ['te', 'hi']) for (const k of Object.keys(SETUP.en).filter((x) => x.startsWith('onb.'))) expect(SETUP[lang][k], `${lang} ${k}`).toBeTruthy();
  });
});

describe('the rules', () => {
  it('resume or LinkedIn link is needed to finish; a LinkedIn link must be a profile address', () => {
    expect(canFinish('jobseeker', { roles: ['Driver'] })).toBe(false);
    expect(canFinish('jobseeker', { resume: 'uploaded' })).toBe(true);
    expect(canFinish('jobseeker', { linkedin: 'https://www.linkedin.com/in/asha' })).toBe(true);
    expect(canFinish('student', {})).toBe(true);
    expect(linkedinOk('linkedin.com/in/asha-rao')).toBe(true);
    expect(linkedinOk('https://in.linkedin.com/in/asha_rao/')).toBe(true);
    expect(linkedinOk('https://linkedin.com/company/acme')).toBe(false);
    expect(linkedinOk('https://linkedin.com.evil.example/in/asha')).toBe(false);
    expect(linkedinOk('javascript:alert(1)')).toBe(false);
  });
  it('the experience band only from dated work, never a guess', () => {
    expect(bandOfMonths(0)).toBe(null);
    expect(bandOfMonths(6)).toBe('0_1');
    expect(bandOfMonths(26)).toBe('1_3');
    expect(bandOfMonths(120)).toBe('8_plus');
  });
  it('the PUT body: empty questions are skipped, the screen is done', () => {
    expect(finishBody({ resume: 'uploaded' })).toEqual({ answers: { roles: [], cities: [], remote: false }, skip: ['roles', 'city', 'pay', 'style'], step: 'results', done: true });
    const b = finishBody({ linkedin: ' https://linkedin.com/in/asha ', roles: ['Data analyst'], remote: true, pay: { amount: '', unit: 'month' }, notice: '30_days', relocate: false });
    expect(b.answers).toEqual({ roles: ['Data analyst'], cities: [], remote: true, linkedin: 'https://linkedin.com/in/asha', notice: '30_days', relocate: false });
    expect(b.skip).toEqual([]);
    expect(finishBody({ pay: { amount: 25000, unit: 'month' } }).answers.pay).toEqual({ amount: 25000, unit: 'month' });
  });
  it('role ideas are read from the resume words', () => {
    expect(resumeWords({ personal: { headline: 'Analyst' }, exp: [{ title: 'Data analyst', description: 'SQL reports' }], skillGroups: [{ value: 'SQL, Excel' }] })).toBe('Analyst\nData analyst\nSQL reports\nSQL, Excel');
  });
});

describe('using it', () => {
  let host; let root; let saves; let done;
  const q = (sel) => document.querySelector(sel);
  const type = async (el, v) => { await act(async () => { const set = Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el), 'value').set; set.call(el, v); el.dispatchEvent(new Event('input', { bubbles: true })); }); };
  const render = async (s = st()) => { await act(async () => { root.render(<MemoryRouter><Onboarding st={s} user={user} save={async (b) => { saves.push(b); return {}; }} status="" onDone={() => { done += 1; }} /></MemoryRouter>); }); };
  beforeEach(() => { saves = []; done = 0; host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
  afterEach(() => { act(() => root.unmount()); host.remove(); });

  it('Finish without a resume or LinkedIn link says so and saves nothing', async () => {
    await render();
    await act(async () => { q('[data-testid="onb-finish"]').click(); });
    expect(saves).toEqual([]);
    expect(done).toBe(0);
    expect(q('[data-testid="onb-need"]').textContent).toBe(SETUP.en['onb.needResume']);
  });

  it('a LinkedIn link, a role and Remote: saved and the results open', async () => {
    await render();
    await type(q('#onb-li'), 'linkedin.com/in/asha-rao');
    await type(q('#onb-role'), 'Data analyst');
    await act(async () => { [...document.querySelectorAll('button')].find((b) => b.textContent === 'Add').click(); });
    await act(async () => { q('[data-testid="onb-remote"]').click(); });
    await act(async () => { q('[data-testid="onb-finish"]').click(); });
    expect(saves).toHaveLength(1);
    expect(saves[0].answers).toMatchObject({ linkedin: 'linkedin.com/in/asha-rao', roles: ['Data analyst'], remote: true });
    expect(saves[0].done).toBe(true);
    expect(saves[0].skip).toEqual(['pay', 'style']);
    expect(done).toBe(1);
  });

  it('a bad LinkedIn link is not taken; at most 3 roles', async () => {
    await render(st({ resume: 'uploaded', roles: ['A', 'B', 'C'] }, ['resume', 'roles']));
    await type(q('#onb-li'), 'linkedin.com/company/acme');
    expect(q('#onb-li').getAttribute('aria-invalid')).toBe('true');
    expect(q('#onb-role')).toBe(null); // full: remove one to add another
    expect(document.body.textContent).toContain(SETUP.en['onb.q2.full']);
    expect(q('[data-testid="onb-have"]')).not.toBe(null);
    await act(async () => { q('[data-testid="onb-finish"]').click(); });
    expect(saves[0].answers.linkedin).toBeUndefined();
    expect(saves[0].answers.roles).toEqual(['A', 'B', 'C']);
  });
});
