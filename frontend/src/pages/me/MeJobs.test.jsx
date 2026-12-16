// My applications (/me/jobs): a card's label follows its status (a card moved back to Saved never says "Applied
// (outside Nm7)"), and a job whose company site was only opened sits in Opened and asks "Did you apply?".
import { describe, expect, it, vi } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';

let apps = [];
vi.mock('../../lib/customerStore', async (real) => ({ ...(await real()), useMe: () => ({ apps, resumes: [{ id: 'r1', name: 'Main' }] }) }));
vi.mock('./savedJobs', async (real) => ({ ...(await real()), useBoardSaved: () => [] }));

const { default: MeJobs, byWho, label, moved, whoOf } = await import('./MeJobs');
const t = (k) => k;
const base = { id: 'jab', company: 'Acme', role: 'Data Analyst', channel: 'link', date: Date.now() - 9 * 864e5, resumeId: 'r1', url: '', notes: '', next: null };
const page = (url = '/me/jobs') => renderToStaticMarkup(<MemoryRouter initialEntries={[url]}><MeJobs /></MemoryRouter>);

describe('the card label follows the status', () => {
  it('Applied says how it was sent; Saved says nothing about applying; Opened says the site was opened', () => {
    expect(label({ ...base, status: 'applied' }, t)).toBe('Applied (outside Nm7)');
    expect(label({ ...base, status: 'interview' }, t)).toBe('Applied (outside Nm7)');
    expect(label({ ...base, status: 'saved' }, t)).toBe('');
    expect(label({ ...base, status: 'opened' }, t)).toBe('Opened company site');
    expect(label({ ...base, status: 'applied', channel: 'nm7' }, t)).toBe('Applied on Nm7');
    expect(label({ ...base, status: 'applied', channel: 'email', sentEmail: { to: 'x' } }, t)).toBe('aa.items.sentByEmail');
    expect(label({ ...base, status: 'applied', channel: '' }, t)).toBe('');
    expect(label({ ...base, status: 'applied', channel: 'platform', platform: 'naukri' }, t)).toBe('Applied on Naukri');
    expect(label({ ...base, status: 'applied', channel: 'platform', platform: '' }, t)).toBe('Applied on a job platform');
  });

  it('moving back to Saved clears the follow-up; moving on to Applied starts the date again', () => {
    const back = moved({ ...base, status: 'applied', followUp: true }, 'saved');
    expect(back.status).toBe('saved');
    expect(back.followUp).toBe(false);
    expect(label(back, t)).toBe('');
    const on = moved({ ...base, status: 'opened' }, 'applied', 123);
    expect([on.status, on.date, on.followUp]).toEqual(['applied', 123, false]);
    expect(moved({ ...base, status: 'applied' }, 'interview').date).toBe(base.date); // later steps keep the date
  });

  it('on the board: a Saved card has no "Applied" label and no follow-up; an Opened card asks "Did you apply?"', () => {
    apps = [{ ...base, status: 'saved', followUp: true }];
    let html = page();
    expect(html).not.toContain('Applied (outside Nm7)');
    expect(html).not.toContain('Follow up?');
    expect(html).not.toContain('col-count-opened'); // no Opened column without Opened cards
    apps = [{ ...base, id: 'j2', status: 'opened' }];
    html = page();
    expect(html).toContain('data-testid="col-count-opened"');
    expect(html).toContain('Opened company site');
    expect(html).toMatch(/data-testid="opened-ask-card"[^>]*>Did you apply to Data Analyst\? <button[^>]*data-testid="opened-yes-card"[^>]*>Yes, I applied/);
    expect(html).not.toContain('Follow up?'); // never a follow-up for an Opened job
    apps = [{ ...base, id: 'j3', status: 'applied' }];
    html = page();
    expect(html).toContain('Applied (outside Nm7)');
    expect(html).toContain('Follow up?');
    expect(html).not.toContain('opened-ask-card');
  });
});

describe('PR J: who applied (Me, Auto Apply, All)', () => {
  const mine = { ...base, id: 'm1', status: 'applied', company: 'Mine Co' };
  const auto = { ...base, id: 'a1', status: 'applied', company: 'Robo Co', origin: 'auto' };
  it('filters by origin; All is the default (PR D1) and an unknown value means All', () => {
    expect(whoOf(null)).toBe('all');
    expect(whoOf('x')).toBe('all');
    expect(whoOf('me')).toBe('me');
    expect(whoOf('auto')).toBe('auto');
    expect(byWho([mine, auto], 'me')).toEqual([mine]);
    expect(byWho([mine, auto], 'auto')).toEqual([auto]);
    expect(byWho([mine, auto], 'all')).toEqual([mine, auto]);
  });
  it('My applications shows the person’s own, with counts on every choice; Auto Apply results shows Auto Apply’s', () => {
    apps = [mine, auto];
    let html = page('/me/jobs?by=me');
    expect(html).toContain('Mine Co');
    expect(html).not.toContain('Robo Co');
    expect(html).toMatch(/data-testid="jobs-who-me"[^>]*>Applied by me \(1\)</);
    expect(html).toMatch(/data-testid="jobs-who-auto"[^>]*>Auto Apply \(1\)</);
    expect(html).toMatch(/data-testid="jobs-who-all"[^>]*>All \(2\)</);
    expect(html).toMatch(/aria-pressed="true"[^>]*data-testid="jobs-who-me"/);
    expect(html).not.toContain('data-testid="aa-results"');
    expect(page('/me/jobs')).toMatch(/aria-pressed="true"[^>]*data-testid="jobs-who-all"/); // PR D1: All first
    html = page('/me/jobs?by=auto');
    expect(html).toContain('Robo Co');
    expect(html).not.toContain('Mine Co');
    expect(html).toContain('data-testid="aa-results"'); // what needs you and what didn't go out
    expect(html).toMatch(/aria-pressed="true"[^>]*data-testid="jobs-who-auto"/);
    html = page('/me/jobs?by=all');
    expect(html).toContain('Robo Co');
    expect(html).toContain('Mine Co');
  });
});
