// The one-tap Approve / Skip page (/auto-apply/confirm#t=…): shows the job and what will be sent with one Confirm;
// expired / used / wrong links get a plain message and Jobs ready; English, Telugu and Hindi strings all exist.
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import PAGES from '../i18n/approve.json';
import { ConfirmView, JOBS_READY, stopOf, taFor, tokenOf } from './AutoApplyConfirm';

const TOKEN = 'eyJ1IjoidTEiLCJpIjoiaTEifQ.0123456789abcdef0123456789abcdef';
const t = taFor('en');
const draw = (props) => renderToStaticMarkup(<MemoryRouter><ConfirmView t={t} token={TOKEN} v={null} st={{}} onConfirm={() => {}} {...props} /></MemoryRouter>);
const VIEW = { status: 'ok', action: 'approve', job: { title: 'Junior Data Analyst', company: 'Acme' }, resumeName: 'Data Analyst version', coverNote: ['I would like to apply.'], answers: [{ question: 'Notice period?', answer: 'Immediate' }] };

describe('one-tap approve link page', () => {
  it('reads the token only from the address fragment', () => {
    expect(tokenOf(`#t=${TOKEN}`)).toBe(TOKEN);
    expect(tokenOf('#t=short')).toBe('');
    expect(tokenOf('')).toBe('');
  });
  it('approve: the job, what will be sent and one Confirm', () => {
    const out = draw({ v: VIEW });
    expect(out).toContain('Approve this application?');
    expect(out).toContain('Junior Data Analyst at Acme');
    expect(out).toContain('What will be sent');
    expect(out).toContain('I would like to apply.');
    expect(out).toContain('Notice period?');
    expect(out).toMatch(/data-testid="aa-link-confirm"[^>]*>Confirm and send</);
  });
  it('skip: no "what will be sent", Confirm skip', () => {
    const out = draw({ v: { ...VIEW, action: 'skip' } });
    expect(out).toContain('Skip this job?');
    expect(out).not.toContain('What will be sent');
    expect(out).toContain('>Confirm skip<');
  });
  it('expired, used, wrong account, missing token: a plain message and Jobs ready, no Confirm', () => {
    for (const [props, text] of [
      [{ v: { status: 'expired', action: 'approve' } }, 'This link has expired.'],
      [{ v: VIEW, st: { stop: 'used' } }, 'This link was already used.'],
      [{ v: { status: 'wrong_user', action: 'skip' } }, 'another Nm7 account'],
      [{ token: '' }, 'This link doesn'],
    ]) {
      const out = draw(props);
      expect(out).toContain(text);
      expect(out).toContain(`href="${JOBS_READY.replace(/&/g, '&amp;')}"`);
      expect(out).not.toContain('aa-link-confirm');
    }
  });
  it('done and server errors', () => {
    expect(draw({ v: VIEW, st: { done: 'applied' } })).toContain('Your application was sent.');
    expect(draw({ v: VIEW, st: { done: 'skipped' } })).toContain('Skipped.');
    expect(draw({ v: VIEW, st: { error: 'Too many tries.' } })).toContain('role="alert"');
    expect(stopOf({ code: 'link_used' })).toBe('used');
    expect(stopOf({ code: 'site_off' })).toBe('');
  });
  it('Telugu and Hindi strings show in those languages', () => {
    expect(taFor('te')('aa.link.confirm.approve')).toBe(PAGES.te['aa.link.confirm.approve']);
    expect(taFor('hi')('aa.link.job', { title: 'A', company: 'B' })).toBe('B में A');
  });
  it('every string is in English, Telugu and Hindi', () => {
    const keys = Object.keys(PAGES.en).filter((k) => k.startsWith('aa.link.'));
    expect(keys.length).toBeGreaterThan(20);
    for (const k of keys) {
      expect(PAGES.te[k], k).toBeTruthy();
      expect(PAGES.hi[k], k).toBeTruthy();
    }
  });
});
